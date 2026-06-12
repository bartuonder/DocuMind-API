<div align="center">

# 🧠 DocuMind API

### Dokümanlarınla konuş — AI destekli, production-grade RAG platformu

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PyTorch](https://img.shields.io/badge/PyTorch-CUDA-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![ONNX](https://img.shields.io/badge/ONNX_Runtime-GPU-005CED?style=for-the-badge&logo=onnx&logoColor=white)](https://onnxruntime.ai/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://docs.docker.com/compose/)

[![Celery](https://img.shields.io/badge/Celery-37814A?style=flat-square&logo=celery&logoColor=white)](https://docs.celeryq.dev/)
[![RabbitMQ](https://img.shields.io/badge/RabbitMQ-FF6600?style=flat-square&logo=rabbitmq&logoColor=white)](https://www.rabbitmq.com/)
[![Redis](https://img.shields.io/badge/Redis-DC382D?style=flat-square&logo=redis&logoColor=white)](https://redis.io/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Qdrant](https://img.shields.io/badge/Qdrant-VectorDB-DC244C?style=flat-square)](https://qdrant.tech/)
[![MLflow](https://img.shields.io/badge/MLflow-0194E2?style=flat-square&logo=mlflow&logoColor=white)](https://mlflow.org/)
[![HuggingFace](https://img.shields.io/badge/🤗_Transformers-FFD21E?style=flat-square)](https://huggingface.co/)
[![Tests](https://img.shields.io/badge/tests-15%2F15_passing-success?style=flat-square)](#-test)

*Doküman yükle → arka planda vektörize edilsin → fine-tune edilmiş modele soru sor, kaynaklı cevap al.*

</div>

---

## ✨ Özellikler

| | Özellik | Teknoloji |
|---|---|---|
| ⚡ | **Asenkron doküman işleme** — anında 202 + Task ID, işlem arka planda | Celery + RabbitMQ |
| 🔍 | **Anlamsal arama** — cosine similarity ile en alakalı parçalar | Qdrant + MiniLM embeddings |
| 🤖 | **Fine-tune edilmiş LLM** — Türkçe QA veri setiyle eğitilmiş Qwen2.5-0.5B | PyTorch + bf16 autocast |
| 🚀 | **GPU inference** — ONNX formatında, CUDAExecutionProvider ile | ONNX Runtime GPU |
| 💾 | **Akıllı önbellek** — tekrarlanan sorular ~25x daha hızlı (8.7s → 0.35s) | Redis |
| 📊 | **Deney takibi** — her eğitim adımının loss ve LR metrikleri | MLflow |
| 🎨 | **Animasyonlu web arayüzü** — sürükle-bırak yükleme, canlı durum, chat | Vanilla JS + CSS |
| 🐳 | **Tek komutla ayağa kalkan stack** — 8 servis, sıfır manuel kurulum | Docker Compose |

---

## 🏗️ Mimari

```mermaid
flowchart LR
    UI[🎨 Web UI] --> API[⚡ FastAPI]
    API -->|"202 + Task ID"| MQ[🐰 RabbitMQ]
    API -->|upload| S3[📦 S3 / MinIO]
    MQ --> W[👷 Celery Worker]
    S3 --> W
    W -->|"chunk + embed (CUDA)"| Q[(🔮 Qdrant)]
    W -->|status| PG[(🐘 PostgreSQL)]
    API -->|similarity search| Q
    API -->|inference| ONNX[🤖 ONNX Runtime GPU]
    API <-->|cache| R[(⚡ Redis)]
    FT[🔬 mlops/finetune] -->|metrics| ML[📊 MLflow]
    FT -->|export| ONNX
```

**Üç ana akış:**

1. **Doküman işleme** — `POST /documents` dosyayı S3'e kaydeder, Celery task'i kuyruğa atar ve anında `202 Accepted` döner. Worker metni chunk'lara böler, HuggingFace embedding modeliyle CUDA üzerinde vektörize eder ve Qdrant'a indeksler.
2. **RAG inference** — `POST /query` soruyu vektörize eder, Qdrant'ta benzerlik araması yapar, bulunan bağlamı fine-tune edilmiş ONNX modeline verir ve kaynak parçalarıyla birlikte cevabı döner. Redis aynı soruları önbellekten karşılar.
3. **MLOps** — `mlops/` modülü PyTorch ile fine-tuning yapar, tüm metrikleri MLflow'a loglar ve modeli tek komutla ONNX'e dönüştürür.

---

## 🚀 Hızlı Başlangıç

```bash
git clone <repo-url> && cd documind-api
cp .env.example .env
docker compose up --build
```

Hepsi bu. `.env.example`, yerel MinIO ile **AWS hesabı gerektirmeden** kutudan çıktığı gibi çalışır.

| Servis | Adres |
|---|---|
| 🎨 Web Arayüzü | http://localhost:8000 |
| 📘 Swagger / OpenAPI | http://localhost:8000/docs |
| 📊 MLflow UI | http://localhost:5000 |
| 🔮 Qdrant Dashboard | http://localhost:6333/dashboard |
| 🐰 RabbitMQ Management | http://localhost:15672 |
| 📦 MinIO Console | http://localhost:9001 |

> ☁️ **Gerçek AWS S3 için:** `.env` içinde `AWS_ACCESS_KEY_ID` ve `AWS_SECRET_ACCESS_KEY` değerlerini girin, `S3_ENDPOINT_URL` alanını boş bırakın.

---

## 📡 API Kullanımı

**1️⃣ Doküman yükle** *(202 Accepted + Task ID)*

```bash
curl -X POST http://localhost:8000/documents \
  -F "file=@document.txt;type=text/plain"
```

```json
{"document_id": "1685483c-...", "task_id": "1b99596a-...", "status": "pending"}
```

**2️⃣ İşlem durumunu izle**

```bash
curl http://localhost:8000/documents/{document_id}
```

**3️⃣ Soru sor**

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Kurumsal planın yıllık fiyatı nedir?", "top_k": 5}'
```

```json
{
  "answer": "DocuMind platformunun kurumsal planı, 4800 dolar olarak tutulur.",
  "sources": [{"document_id": "...", "chunk_index": 0, "text": "...", "score": 0.57}],
  "cached": false
}
```

---

## 🔬 MLOps: Fine-Tuning → ONNX

Model, Türkçe soru-cevap veri setiyle (`mlops/data/train.jsonl`) eğitilir; loss her adımda MLflow'a loglanır:

```powershell
$env:MLFLOW_TRACKING_URI="sqlite:///mlflow.db"
python -m mlops.finetune --dataset mlops/data/train.jsonl --epochs 3 --batch-size 2 --max-length 256
```

📉 *Referans eğitim (RTX 4070 Super, bf16):* loss `3.73 → 1.82`, 90 adım, ~30 saniye.

Eğitilen modeli ONNX'e dönüştür:

```powershell
python -m mlops.onnx_converter --model-dir artifacts/finetuned --output models/generator.onnx
```

Deneyleri görüntüle:

```powershell
python -m mlflow ui --backend-store-uri sqlite:///mlflow.db
```

Veri seti formatı:

```json
{"question": "DocuMind nedir?", "answer": "DocuMind, yüklediğiniz dokümanları..."}
```

---

## 💻 Yerel Geliştirme (Windows + CUDA)

```powershell
python -m venv .venv
.venv\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cu126
.venv\Scripts\pip install -r requirements.txt

docker compose up -d postgres rabbitmq redis qdrant minio minio-init

.venv\Scripts\python -m alembic upgrade head
.venv\Scripts\python -m celery -A app.worker.celery_app:celery_app worker --loglevel=info --pool=solo
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

> 💡 Yerel çalıştırmada servis adresleri `localhost` olacak şekilde ortam değişkenlerini ayarlayın (`DATABASE_URL`, `QDRANT_URL`, `S3_ENDPOINT_URL=http://localhost:9000`, `GENERATOR_ONNX_PATH=models/generator.onnx`).

---

## 🧪 Test

```bash
pytest tests/ -v
```

✅ 15/15 — API endpoint'leri, önbellek davranışı, chunking ve doğrulama kuralları; tüm dış bağımlılıklar dependency injection ile izole edilmiştir.

---

## 📁 Proje Yapısı

```
📦 documind-api
├── 🌐 app/
│   ├── api/          → Router'lar ve dependency injection
│   ├── core/         → Config, DB, AWS, Redis istemcileri
│   ├── models/       → SQLAlchemy modelleri
│   ├── schemas/      → Pydantic şemaları
│   ├── services/     → S3, chunking, vektör store, cache, RAG
│   ├── ml/           → Embedding modeli + ONNX generator
│   ├── static/       → Animasyonlu web arayüzü
│   └── worker/       → Celery task'leri
├── 🔬 mlops/          → Fine-tuning, dataset, ONNX converter
├── 🗃️ alembic/        → Veritabanı migration'ları
├── 🧪 tests/          → PyTest suite
├── 🐳 docker-compose.yml
└── 📜 requirements.txt
```

---

## 🛣️ Yol Haritası

- [ ] 🔐 API key / JWT kimlik doğrulama
- [ ] 📄 PDF ve DOCX desteği
- [ ] 💬 Sohbet geçmişi hafızası
- [ ] 🧠 KV-cache'li ONNX export ile daha hızlı üretim
- [ ] 📈 Prometheus + Grafana izleme
- [ ] ☸️ Kubernetes / Helm chart

---

<div align="center">

**FastAPI · PyTorch · ONNX Runtime · Qdrant · Celery · MLflow** ile ❤️ kullanılarak geliştirildi

⭐ Beğendiysen yıldızlamayı unutma!

</div>
