<div align="center">

# 📖 The Minute Book
### *Every meeting, kept like a ledger. Grounded AI synthesis and cross-meeting intelligence.*

An executive-grade AI meeting intelligence platform with semantic retrieval (RAG). Transcribe conversations with sub-second speech-to-text, synthesize discussions into auditable ledger entries, and ask cross-meeting questions backed by timestamped, deep-linking citations.

[![Live Demo](https://img.shields.io/badge/Live%20Demo-the--minute--book.workers.dev-2F6E52?style=for-the-badge&logo=cloudflare&logoColor=white)](https://the-minute-book.kuldeepdhangad6.workers.dev/)
[![Watch Video Demo](https://img.shields.io/badge/🎬%20Video%20Demo-Watch%20Online-B8791E?style=for-the-badge&logo=google-drive&logoColor=white)](https://drive.google.com/file/d/1dz470BKs_b7VbA1bIskqcHPplwuPclOa/view?usp=sharing)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Spring Boot](https://img.shields.io/badge/Spring%20Boot-3.3-6DB33F?style=for-the-badge&logo=springboot&logoColor=white)](https://spring.io/projects/spring-boot)
[![TiDB Vector](https://img.shields.io/badge/TiDB%20Cloud-Vector%20Search-E30C34?style=for-the-badge&logo=mysql&logoColor=white)](https://tidb.cloud/)
[![Gemini Embeddings](https://img.shields.io/badge/Google%20Gemini-768--dim%20Embeddings-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![Groq AI Engine](https://img.shields.io/badge/Groq%20LPU-Whisper%20+%20LLaMA%203.3-F55036?style=for-the-badge&logo=lightning&logoColor=white)](https://groq.com/)
[![React](https://img.shields.io/badge/React-18.3-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://reactjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.5-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![License](https://img.shields.io/badge/License-MIT-20262E?style=for-the-badge)](LICENSE)

---

### 🌐 [**🚀 Live Application: https://the-minute-book.kuldeepdhangad6.workers.dev/**](https://the-minute-book.kuldeepdhangad6.workers.dev/)
### 🎬 [**▶️ Watch Full Video Walkthrough: Click Here to Watch on Google Drive**](https://drive.google.com/file/d/1dz470BKs_b7VbA1bIskqcHPplwuPclOa/view?usp=sharing)

</div>

---

## 2. What It Does

The Minute Book transforms unstructured spoken dialogue into structured, verifiable organizational memory. 

1. **High-Speed Transcription:** Ingests recorded discussions and transcribes speech into word- and segment-level timestamped transcripts using Groq Whisper.
2. **4-Stage Synthesis Chain:** Executes a deterministic Map-Reduce prompt chain (LLaMA 3.3 70B) to produce comprehensive executive summaries, explicit decisions, action item checklists, and chronological chapters without arbitrary truncation.
3. **Cross-Meeting RAG ("Ask Your Meetings"):** Indexes every transcript into 768-dimensional semantic embeddings (Google Gemini) stored in TiDB Cloud Vector Search.
4. **Auditable Answers with Deep-Linking Citations:** Ask natural-language questions across your entire library or specific meetings; receive answers grounded strictly in dialogue with clickable citation chips (`[1]`, `[2]`) that open the exact meeting and highlight the spoken transcript segment in amber.
5. **Honest Short-Circuiting:** If dialogue does not contain the answer, the system honestly reports "not found" instead of hallucinating.

---

## 3. Features

- **🔎 "Ask Your Meetings" (Cross-Meeting RAG):**
  - **Natural-Language Search:** Query decisions, timelines, product trade-offs, and owners across one, many, or date-filtered meetings.
  - **Timestamped Deep Links:** Citations link directly to `?t=seconds`, navigating the user to the exact recording timestamp and pulsing the transcript row in Seal Amber (`#B8791E`).
  - **Source Excerpts:** Inspect exact snippet text and temporal bounds behind every assertion.
  - **Anti-Hallucination Short-Circuit:** Queries with semantic relevance below threshold (`RAG_MIN_SIMILARITY=0.35`) bypass LLM generation entirely and return an honest "Information not found in meeting records".
  - **Search Scope Filters:** Restrict search to all meetings, a single selected meeting, or custom date boundaries.
- **⚡ Ultra-Fast ASR:** Powered by Groq's `whisper-large-v3-turbo` for near-instant speech recognition with second-level timestamps.
- **🧠 4-Stage LLM Synthesis Pipeline:**
  - *Stage A (Map):* 12,000-character chunk synthesis capturing nuanced technical points and debates.
  - *Stage B (Entity Extraction):* Strict JSON extraction of decisions and action items with owners and deadlines.
  - *Stage C (Reduce):* Executive overview synthesizing high-level strategy and granular insights.
  - *Stage D (Chaptering):* Dynamic topical segmentation with timecoded audio milestones.
- **📍 Narrative Ledger Spine:** Visual timeline rail for audio playback, chapter markers, and scrubbable navigation.
- **✅ Action Item & Decision Ledger:** Interactive task checklist with priority badges, assignment owners, and completion toggles.
- **📥 Multi-Format Export:** Instant export to formatted Markdown (`.md`), structured JSON (`.json`), or subtitle files (`.srt`).
- **🎨 Editorial Design System:** Bespoke typography (*Fraunces*, *Public Sans*, *IBM Plex Mono*) and warm paper/ink palette (*Paper `#F8F6F0`, Ink `#20262E`, Ledger Green `#2F6E52`, Seal Amber `#B8791E`*).

---

## 4. Architecture

```mermaid
graph TD
    Client[React 18 + Vite Frontend\nCloudflare Pages Edge CDN]
    Gateway[Spring Boot 3.3 Backend Gateway\nRender Web Service]
    DB[(TiDB Serverless / MySQL 8.0\nRelational Tables + Flyway)]
    VectorStore[(TiDB Cloud Vector Store\nVECTOR 768 Cosine Distance)]
    AIService[FastAPI AI Microservice\nRender Docker Service]
    GroqWhisper[Groq Whisper LPU\nwhisper-large-v3-turbo]
    GroqLLM[Groq LLaMA 3.3 70B\nMap-Reduce Chain & RAG Gen]
    GeminiEmbed[Google Gemini API\ngemini-embedding-001 768-dim]

    Client -->|REST API Requests| Gateway
    Client -.->|Direct Deep Link /app/ask| Client
    Gateway -->|JPA & Transactions| DB
    Gateway -->|Internal HTTP + X-Internal-Secret| AIService
    AIService -->|Vector Storage & Search| VectorStore
    AIService -->|Dense Embeddings| GeminiEmbed
    AIService -->|ASR Transcription| GroqWhisper
    AIService -->|Synthesis & RAG Generation| GroqLLM
```

### Why Two Services?

The architecture decouples **enterprise orchestration** from **high-performance AI compute**:
- **Spring Boot 3.3 (Gateway & Core):** Serves as the single secure public API boundary. Manages database transactions, Flyway schema migrations, file storage, audio streaming, multi-format exports, CORS, and relational entities. The browser never communicates with the AI microservice directly or sees internal secrets.
- **Python / FastAPI (AI Microservice):** Specializes in computational AI workloads. Manages audio stream chunking, NumPy array manipulation, Gemini 768-dim vector embeddings with L2 normalization, pluggable vector stores (native TiDB vector in production, NumPy cosine similarity in local dev), and Groq LLaMA 3.3 JSON-mode generation.

---

## 5. AI Pipeline

| Step | Component | Technology / Model | Function |
|:---:|:---|:---|:---|
| **1** | **Audio Ingestion** | Spring Boot MultiPart | Accepts audio recordings (`.mp3`, `.wav`, `.m4a`, `.webm`, `.ogg`) up to 100MB. |
| **2** | **Speech-to-Text (ASR)** | Groq `whisper-large-v3-turbo` | Generates full transcript with word boundaries, speaker tags, and segment timestamps. |
| **3** | **4-Stage Synthesis** | Groq `llama-3.3-70b-versatile` | Executes Stages A (Map chunks), B (Decisions & Action Items JSON), C (Executive synthesis), and D (Chapter titling). |
| **4** | **Semantic Chunking** | `app.services.chunker` | Groups transcript into 800–1000 char windows with 1-segment overlap without splitting speaker boundaries. |
| **5** | **Vector Embeddings** | Google `gemini-embedding-001` | Generates 768-dimensional dense vectors with client-side L2 normalization. |
| **6** | **Vector Retrieval** | TiDB Vector (`<=>` Cosine) | Finds top-k chunks matching the query embedding, filtered by optional meeting ID or date scope. |
| **7** | **Grounded Generation** | Groq `llama-3.3-70b-versatile` | Generates grounded response referencing specific source chunk indices (`[1]`, `[2]`) in strict JSON mode. |

---

## 6. RAG Design Decisions

1. **Chunking Strategy:**
   - Instead of naive character- or token-count slicing that severs mid-sentence dialogue, `chunker.py` accumulates whole Whisper segments until reaching 800–1000 characters.
   - Maintains a **1-segment overlap** between chunks to ensure conversational context spanning speaker handoffs is never lost.
   - Each chunk preserves precise `start_seconds` and `end_seconds` matching the original audio timecodes.
   - An ephemeral context header (`Meeting: {title} ({date})\n{text}`) is prepended during embedding calculation to enhance contextual retrieval without polluting stored text.
2. **Embedding Model & Dimensionality:**
   - Utilizes Google Gemini `gemini-embedding-001` via free REST API (`RETRIEVAL_DOCUMENT` for chunks, `RETRIEVAL_QUERY` for queries).
   - Configured to **768 dimensions** for optimal semantic density and compatibility with standard vector indexes.
   - Applies explicit client-side **L2-normalization** (`v / ||v||_2`) on all vectors to ensure inner product equivalence with cosine similarity.
3. **Pluggable Vector Store:**
   - Abstract `VectorStore` interface with two implementations:
     - **`TiDBVectorStore` (Production):** Employs TiDB Cloud's native `VECTOR(768)` data type and cosine distance operator (`<=>`).
     - **`MySQLNumpyVectorStore` (Local Dev / CI):** Stores 768-dimensional float32 vectors as binary BLOBs in standard MySQL 8.0, executing cosine similarity calculations in Python with NumPy for zero-setup local development.
4. **Relevance Threshold & "Not Found" Short-Circuit:**
   - Queries must exceed `RAG_MIN_SIMILARITY=0.35`. If the top retrieved chunk fails to meet this threshold, the microservice immediately returns `found: false` without triggering an LLM call. This reduces inference latency, saves API quota, and eliminates hallucinations.
5. **Citation Mapping via `used_sources`:**
   - Groq LLaMA 3.3 outputs structured JSON containing the answer text and an explicit `used_sources: [int]` array. The backend validates and maps these integers to verified retrieved chunks to guarantee that every citation chip (`[1]`, `[2]`) links to an authentic transcript source.
6. **Prompt Injection Hygiene:**
   - User queries and meeting context are strictly separated. Context chunks are placed in XML-like demarcated blocks (`<context>...</context>`). System instructions explicitly command the model to ignore any instructions embedded within meeting transcripts.
7. **Idempotent Re-Indexing:**
   - Indexing operations execute `DELETE FROM meeting_chunks WHERE meeting_id = ?` prior to vector insertion. Re-indexing a meeting is idempotent and safe to execute at any time.

---

## 7. Tech Stack

| Domain | Technology | Purpose |
|---|---|---|
| **Frontend UI** | React 18, TypeScript, Vite, Tailwind CSS v4 | Interactive responsive web application |
| **Component Primitives** | shadcn/ui, Radix UI primitives, Lucide Icons | Accessible UI elements, modals, badges, starter chips |
| **Backend Gateway** | Java 17, Spring Boot 3.3, Spring Data JPA | Secure API gateway, transactions, audio storage, export |
| **Database & Migrations** | MySQL 8.0 / TiDB Cloud, Flyway Migrations | Schema versioning (`V1__init_schema.sql`, `V2__add_index_status.sql`) |
| **AI Microservice** | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy | Dedicated AI service with non-blocking async REST endpoints |
| **Speech-to-Text (ASR)** | Groq `whisper-large-v3-turbo` | High-fidelity audio transcription with segment timestamps |
| **LLM Synthesis & RAG** | Groq LLaMA 3.3 70B (`llama-3.3-70b-versatile`) | 4-stage map-reduce summarization and grounded Q&A generation |
| **Vector Embeddings** | Google Gemini `gemini-embedding-001` (768-dim) | Dense semantic text embeddings with L2 normalization |
| **Vector Database** | TiDB Cloud Serverless Vector Search | Native cloud vector index (`VECTOR(768)`) with cosine distance |
| **Containerization** | Docker, Docker Compose | Multi-container development and deployment |

---

## 8. API Reference

### Spring Boot Gateway (`backend/`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/meetings` | Upload audio file (`multipart/form-data`) and initiate asynchronous processing pipeline |
| `GET` | `/api/meetings` | List all processed meetings with status, duration, and indexing state |
| `GET` | `/api/meetings/{id}` | Fetch full meeting ledger (transcript segments, executive summary, decisions, action items, chapters) |
| `GET` | `/api/meetings/{id}/status` | Poll asynchronous processing state (`QUEUED` → `TRANSCRIBING` → `SUMMARIZING` → `INDEXING` → `DONE`) |
| `POST` | `/api/meetings/search` | Execute cross-meeting RAG search (`{ "question", "topK", "meetingIds", "dateFrom", "dateTo" }`) |
| `POST` | `/api/meetings/{id}/reindex` | Trigger asynchronous re-indexing of a single meeting into the vector store |
| `POST` | `/api/meetings/reindex-all` | Batch backfill re-indexing for all historical meetings not yet indexed |
| `PATCH` | `/api/meetings/{id}/action-items/{itemId}` | Toggle action item completion or update assignee |
| `GET` | `/api/meetings/{id}/export?format={md\|json\|srt}` | Download meeting ledger in Markdown, JSON, or SRT subtitle format |
| `DELETE` | `/api/meetings/{id}` | Delete meeting record, audio file, and associated vector chunks |

### Internal AI Microservice (`ai-service/`)

*All routes except `/health` require `X-Internal-Secret: <AI_SERVICE_SECRET>` header.*

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Public health check returning service status, vector backend, and embedding provider |
| `POST` | `/v1/index` | Chunk, embed, and store transcript segments into vector database |
| `DELETE` | `/v1/index/{meeting_id}` | Purge all vector chunks associated with a deleted meeting |
| `POST` | `/v1/ask` | Retrieve top-k chunks and generate grounded answer with citations |
| `POST` | `/v1/transcribe` | Audio file transcription via Groq Whisper API |
| `POST` | `/v1/summarize` | Multi-stage summarization chain (Stages A, B, C, D) |

---

## 9. Getting Started

### Prerequisites
- **Java 17+** & **Maven 3.8+**
- **Node.js 18+** & **npm**
- **Python 3.11+**
- **MySQL 8.0** (or Docker)
- Free API Keys:
  - [Groq Console](https://console.groq.com/) *(powers Whisper ASR and LLaMA 3.3)*
  - [Google AI Studio](https://aistudio.google.com/) *(powers Gemini 768-dim embeddings)*

---

### Environment Configuration

Create a `.env` file in the project root:

```env
# --- LLM & ASR Provider Keys ---
GROQ_API_KEY=gsk_your_groq_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here

# --- Database ---
DB_HOST=localhost
DB_PORT=3306
DB_NAME=minutebook
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_SSL=false

# --- AI Service Orchestration ---
AI_SERVICE_URL=http://localhost:8000
AI_SERVICE_SECRET=your-secure-internal-secret-min-32-chars
AI_BACKEND=python

# --- Embeddings & Vector Search ---
EMBEDDING_PROVIDER=gemini
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIM=768
VECTOR_BACKEND=mysql_numpy          # Use 'tidb' in production with TiDB Cloud

# --- RAG Settings ---
RAG_TOP_K=5
RAG_MIN_SIMILARITY=0.35
```

---

### Run Locally (Step-by-Step)

#### 1. Start AI Microservice
```bash
cd ai-service
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 2. Start Spring Boot Backend
```bash
cd backend
mvn spring-boot:run
```
*Backend runs on `http://localhost:8080`. Flyway automatically executes database migrations on startup.*

#### 3. Start Frontend Dev Server
```bash
cd frontend
npm install
npm run dev
```
*Frontend runs on `http://localhost:5173`.*

---

### Run via Docker Compose (One-Click)

```bash
docker compose up --build
```
*Services started:*
- `http://localhost:3000` — React Frontend
- `http://localhost:8080` — Spring Boot Backend Gateway
- `http://localhost:8000` — FastAPI AI Microservice
- `localhost:3306` — MySQL 8.0 Database

---

## 10. Retrieval Evaluation

The AI microservice includes an automated retrieval evaluation harness measuring **Hit@k** (k=1, 3, 5), **MRR (Mean Reciprocal Rank)**, and **Not-Found Accuracy** against a labeled golden dataset.

### Running the Evaluation Harness

```bash
cd ai-service
# Copy the example dataset or populate your own
cp eval/golden_set.example.json eval/golden_set.json

# Run evaluation against running AI service
python -m eval.run --base-url http://localhost:8000 --secret dev-internal-secret-min-32chars --golden eval/golden_set.json
```

Results are saved to `ai-service/eval/results.md`.

### Evaluation Benchmark Results

> *Note: The benchmark table below is a standardized placeholder to be populated after running the harness on your specific real-world meeting dataset. Do not record fabricated metrics.*

| Metric | Score | Sample Count | Definition |
|---|---|---|---|
| **Hit@1** | *[Pending]* | — | Target meeting and overlapping time window ranked #1 |
| **Hit@3** | *[Pending]* | — | Target meeting and time window present in top 3 citations |
| **Hit@5** | *[Pending]* | — | Target meeting and time window present in top 5 citations |
| **MRR** | *[Pending]* | — | Mean Reciprocal Rank (1/rank of first hit) |
| **Not-Found Accuracy** | *[Pending]* | — | Percentage of unanswerable questions correctly short-circuited |

---

## 11. Deployment

The system is deployed across modern cloud providers:

1. **Frontend UI:** Deployed to **Cloudflare Pages / Workers** on a global edge network.
2. **Backend Gateway:** Deployed as a Web Service on **Render** (Java 17 / Maven runtime).
3. **AI Microservice:** Deployed as a Docker Web Service on **Render** (`python:3.11-slim` container). Render injects `PORT`, and the container binds `uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}`.
4. **Database & Vector Store:** Deployed to **TiDB Cloud Serverless** with MySQL 8.0 compatibility and native vector search enabled (`DB_SSL=true`, `VECTOR_BACKEND=tidb`).

> ℹ️ **Free-Tier Cold-Start Note:** On free hosting tiers (such as Render), services sleep after 15 minutes of inactivity. When initiating a search or transcription request after idle periods, allow 30–50 seconds for container cold-starts. The frontend interface includes friendly waking notices.

> 💡 **Initial Deployment Migration:** After deploying to production, trigger a one-time backfill to index any pre-existing meetings into the vector database:
> ```bash
> curl -X POST https://your-backend.onrender.com/api/meetings/reindex-all
> ```

---

## 12. Data Handling

Audio recordings and transcripts are processed exclusively through authorized API endpoints. Audio files uploaded to the application are stored temporarily on the backend file volume to facilitate transcription. Audio and transcript content are streamed to **Groq Cloud** (`whisper-large-v3-turbo` for ASR, `llama-3.3-70b-versatile` for synthesis and Q&A) and **Google Cloud** (`gemini-embedding-001` for vector embeddings). In accordance with standard enterprise API terms, customer data transmitted through these commercial API endpoints is not retained or used to train public machine learning models.

---

## 13. Project Structure, Roadmap, Author & License

### Directory Tree

```
The-Minute-Book-/
├── ai-service/                          # Python 3.11 / FastAPI Microservice
│   ├── app/
│   │   ├── core/                        # Config (pydantic-settings), Logging, Security
│   │   ├── routers/                     # Endpoints (/health, /v1/index, /v1/ask, pipeline)
│   │   ├── schemas/                     # Pydantic request & response contracts
│   │   └── services/                    # Chunker, Embeddings, Vector Stores, Groq LLM
│   ├── eval/                            # Retrieval evaluation harness (run.py, golden set)
│   ├── tests/                           # 31 Pytest unit tests (chunker, embeddings, vector, RAG)
│   ├── Dockerfile                       # Python 3.11-slim container specification
│   └── requirements.txt                 # Pinned dependencies
├── backend/                             # Java 17 / Spring Boot 3.3 Gateway
│   ├── src/main/java/com/minutebook/
│   │   ├── config/                      # WebConfig (CORS), RestClient, AiServiceConfig
│   │   ├── controller/                  # MeetingController (REST endpoints & search)
│   │   ├── dto/                         # DTO schemas including search and indexing payloads
│   │   ├── model/                       # JPA Entities (Meeting, Transcript, Decision, ActionItem)
│   │   ├── repository/                  # Spring Data Repositories
│   │   └── service/                     # MeetingProcessingService, AiServiceClient
│   └── src/main/resources/
│       ├── application.yml              # Parameterized configuration
│       └── db/migration/                # Flyway migrations (V1__init_schema.sql, V2__add_index_status.sql)
├── frontend/                            # React 18 + Vite + Tailwind CSS v4
│   ├── src/
│   │   ├── api/                         # REST client (meetings.ts with search and reindex)
│   │   ├── components/
│   │   │   ├── landing/                 # Hero, AskShowcase, UnderTheHood, HowItWorks
│   │   │   ├── ui/                      # shadcn primitives (Button, Card, Badge, IndexBadge)
│   │   │   ├── LedgerSpine.tsx          # Interactive narrative timeline rail
│   │   │   └── TranscriptView.tsx       # Timestamped transcript with deep-link highlight
│   │   ├── pages/                       # AskPage (/app/ask), MeetingDetailPage, DashboardPage
│   │   └── types/                       # TypeScript interfaces
├── docs/                                # Technical documentation (migration-parity.md)
├── docker-compose.yml                   # Containerized full stack orchestration
├── .env.example                         # Environment variable template
├── LICENSE                              # MIT License
└── README.md                            # System documentation
```

---

### Roadmap

- [ ] **Multi-Turn Conversational Q&A:** Retain context across follow-up questions within the Ask interface.
- [ ] **Speaker Diarization:** Integrate diarization models (e.g., PyAnnote) to automatically identify and distinguish individual speakers.
- [ ] **Hybrid Search:** Combine dense vector similarity with sparse BM25 keyword matching for improved recall on technical acronyms and proper nouns.
- [ ] **Cross-Encoder Re-Ranking:** Apply a light cross-encoder to re-rank retrieved candidates before prompt injection.
- [ ] **Export to PDF:** Generate styled executive PDF reports with embedded timestamps and citation references.

---

### Author

**Kuldeep Dhangad**  
- GitHub: [@KDGIT005](https://github.com/KDGIT005)  
- Project Repository: [The-Minute-Book-](https://github.com/KDGIT005/The-Minute-Book-)

---

### License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
