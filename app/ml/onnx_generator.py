from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime as ort
from transformers import AutoTokenizer

from app.core.config import get_settings


class OnnxGenerator:
    def __init__(self, onnx_path: str, tokenizer_name: str, max_new_tokens: int) -> None:
        self.max_new_tokens = max_new_tokens
        self.tokenizer = AutoTokenizer.from_pretrained(tokenizer_name)
        providers = (
            ["CUDAExecutionProvider", "CPUExecutionProvider"]
            if "CUDAExecutionProvider" in ort.get_available_providers()
            else ["CPUExecutionProvider"]
        )
        self.session = ort.InferenceSession(onnx_path, providers=providers)

    def generate(self, prompt: str) -> str:
        input_ids = self.tokenizer(prompt, return_tensors="np").input_ids.astype(np.int64)
        eos_token_id = self.tokenizer.eos_token_id
        generated: list[int] = []
        for _ in range(self.max_new_tokens):
            attention_mask = np.ones_like(input_ids)
            logits = self.session.run(
                None, {"input_ids": input_ids, "attention_mask": attention_mask}
            )[0]
            next_token = int(np.argmax(logits[0, -1]))
            if next_token == eos_token_id:
                break
            generated.append(next_token)
            input_ids = np.concatenate([input_ids, [[next_token]]], axis=1)
        return self.tokenizer.decode(generated, skip_special_tokens=True).strip()


@lru_cache
def get_generator() -> OnnxGenerator:
    settings = get_settings()
    if not Path(settings.generator_onnx_path).exists():
        raise FileNotFoundError(settings.generator_onnx_path)
    return OnnxGenerator(
        onnx_path=settings.generator_onnx_path,
        tokenizer_name=settings.generator_model_name,
        max_new_tokens=settings.max_new_tokens,
    )
