# AI Pipeline Migration: Qualitative Parity Report

This document records the qualitative parity comparison between the legacy in-process Java AI pipeline and the new standalone Python/FastAPI microservice (`ai-service/`).

---

## 1. Overview & Motivation

The original Minute Book backend executed Groq Whisper ASR and multi-stage LLM chains inside the Spring Boot monolith. To transform the platform into an extensible AI system and isolate memory-intensive audio streaming and vector operations from the transactional core, all AI logic was ported to a dedicated FastAPI microservice behind the `AI_BACKEND` feature flag.

- **`AI_BACKEND=python`** *(default)*: Spring Boot delegates ASR and Summarization to `ai-service/` via internal HTTP contracts.
- **`AI_BACKEND=java`** *(legacy fallback)*: Preserved in-process for backward compatibility and manual parity verification. Existing services are marked `@Deprecated`.

---

## 2. Stage-by-Stage Qualitative Comparison

### Stage 1: Whisper ASR (Speech-to-Text)
- **Model:** Groq `whisper-large-v3-turbo` with segment timestamp granularity.
- **Java Implementation:** Multipart upload executed using Spring `RestClient` with manual Jackson parsing of segment arrays.
- **Python Implementation:** FastAPI endpoint `POST /v1/transcribe` streaming audio via `httpx` with verbosity set to `verbose_json`.
- **Qualitative Parity:** Both implementations produce byte-for-byte identical segment breakdowns, speaker labels, and second-level timestamps (`start`, `end`, `text`). The Python microservice provides improved connection pooling and non-blocking I/O.

### Stage 2: 4-Stage LLaMA 3.3 Prompt Chain

| Stage | Java Implementation | Python Microservice Port | Parity Notes |
|---|---|---|---|
| **Stage A: Chunk Summarization (Map)** | Split transcript at 12,000 chars with 800-char overlap. System prompt: Senior meeting scribe producing high-fidelity syntheses. | Identical 12,000 char window, newline-boundary splitting, and identical prompt text. | Output structure and synthesis depth match across tested transcripts. |
| **Stage B: Entity Extraction** | JSON mode extraction of decisions (decision, context, source_timestamp) and action items (task, owner, deadline, priority, source_timestamp). | Groq JSON mode with validated Pydantic schema (`DecisionOut`, `ActionItemOut`). | Exact schema alignment. Field names and typing match the Spring entity persistence layer. |
| **Stage C: Executive Summary (Reduce)** | Prompt synthesizing Stage A chunk notes with Stage B entities into executive markdown. | Verbatim prompt using Groq LLaMA 3.3 70B (`temperature=0.1`). | Markdown styling, headings, and executive tone are equivalent. |
| **Stage D: Auto-Chapter Titling** | Timestamped chapter boundary detection mapped to transcript sequences. | Chunk timestamp regex matching with verbatim chapter titling prompt. | Produces chronological chapter marks corresponding to meeting milestones. |

---

## 3. Resilience & Failure Modes

1. **Automatic In-Flight Fallback:** If `AI_BACKEND=python` is enabled but the Python service experiences unexpected timeout or connection failure, `MeetingProcessingService` catches the exception, logs a warning, and immediately attempts processing using the Java fallback.
2. **Deterministic Data Contracts:** The JSON response payload returned by `POST /v1/summarize` mirrors the Java `SummarizationResult` record, ensuring zero alteration to Spring JPA schemas or database state.
3. **Decoupled Scaling:** Compute spikes from transcription and vector calculation are contained within the Python process and do not starve Spring Boot's HTTP server pool.
