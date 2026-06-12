import argparse
from pathlib import Path

import mlflow
import torch
from torch.optim import AdamW
from torch.utils.data import DataLoader
from transformers import AutoModelForCausalLM, AutoTokenizer, get_linear_schedule_with_warmup

from app.core.config import get_settings
from mlops.dataset import InstructionDataset
from mlops.onnx_converter import convert_to_onnx


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--model-name", default=None)
    parser.add_argument("--output-dir", default="artifacts/finetuned")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--learning-rate", type=float, default=2e-5)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--warmup-ratio", type=float, default=0.1)
    parser.add_argument("--export-onnx", action="store_true")
    return parser.parse_args()


def train(args: argparse.Namespace) -> None:
    settings = get_settings()
    model_name = args.model_name or settings.generator_model_name
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(model_name).to(device)

    dataset = InstructionDataset(args.dataset, tokenizer, max_length=args.max_length)
    dataloader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True)

    optimizer = AdamW(model.parameters(), lr=args.learning_rate)
    total_steps = len(dataloader) * args.epochs
    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=int(total_steps * args.warmup_ratio),
        num_training_steps=total_steps,
    )

    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    mlflow.set_experiment(settings.mlflow_experiment_name)

    with mlflow.start_run():
        mlflow.log_params(
            {
                "model_name": model_name,
                "epochs": args.epochs,
                "batch_size": args.batch_size,
                "learning_rate": args.learning_rate,
                "max_length": args.max_length,
                "dataset_size": len(dataset),
                "device": str(device),
            }
        )

        use_amp = device.type == "cuda" and torch.cuda.is_bf16_supported()
        global_step = 0
        model.train()
        for epoch in range(args.epochs):
            epoch_loss = 0.0
            for batch in dataloader:
                batch = {key: value.to(device) for key, value in batch.items()}
                with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=use_amp):
                    outputs = model(**batch)
                    loss = outputs.loss
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()
                scheduler.step()
                optimizer.zero_grad()

                epoch_loss += loss.item()
                global_step += 1
                mlflow.log_metric("train_loss", loss.item(), step=global_step)
                mlflow.log_metric("learning_rate", scheduler.get_last_lr()[0], step=global_step)

            avg_loss = epoch_loss / len(dataloader)
            mlflow.log_metric("epoch_loss", avg_loss, step=epoch)

        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        model.save_pretrained(output_dir)
        tokenizer.save_pretrained(output_dir)
        mlflow.log_artifacts(str(output_dir), artifact_path="model")

        if args.export_onnx:
            onnx_path = output_dir / "model.onnx"
            convert_to_onnx(str(output_dir), str(onnx_path))
            mlflow.log_artifact(str(onnx_path), artifact_path="onnx")


if __name__ == "__main__":
    train(parse_args())
