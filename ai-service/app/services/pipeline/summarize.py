"""
4-stage LLaMA summarization chain — Python port of Java SummarizationService.

Stage A: Chunk summarization (map step)
Stage B: Decision & action item extraction (structured JSON)
Stage C: Final executive summary (reduce step)
Stage D: Auto-chapter titling

Chunk size / overlap match the Java implementation:
  CHUNK_SIZE_CHARS = 12000
  OVERLAP_CHARS = 800

All prompts are verbatim copies from the Java SummarizationService.
JSON output schema is identical so Spring DB mapping is unchanged.
"""

from __future__ import annotations

import re
from typing import Optional

from app.core.logging import get_logger
from app.schemas.pipeline import (
    ActionItemOut,
    ChapterOut,
    DecisionOut,
    SummarizeResponse,
)
from app.services import llm as llm_service

log = get_logger(__name__)

CHUNK_SIZE_CHARS = 12000
OVERLAP_CHARS = 800


# ── Text helpers ──────────────────────────────────────────────────────────────

def _format_timestamp(seconds: float) -> str:
    total = int(seconds)
    hrs = total // 3600
    mins = (total % 3600) // 60
    secs = total % 60
    if hrs > 0:
        return f"{hrs}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def _build_timestamped_transcript(segments: list[dict]) -> str:
    lines = []
    for seg in segments:
        ts = _format_timestamp(seg.get("start", 0.0))
        speaker = seg.get("speaker") or "Speaker"
        text = seg.get("text", "").strip()
        lines.append(f"[{ts}] {speaker}: {text}")
    return "\n".join(lines)


def _split_into_chunks(text: str) -> list[str]:
    if len(text) <= CHUNK_SIZE_CHARS:
        return [text]
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE_CHARS, len(text))
        if end < len(text):
            last_newline = text.rfind("\n", start, end)
            if last_newline > start + CHUNK_SIZE_CHARS // 2:
                end = last_newline + 1
        chunks.append(text[start:end])
        start = end - OVERLAP_CHARS
        if start < 0:
            start = 0
    return chunks


def _extract_first_timestamp(chunk_text: str) -> str:
    m = re.search(r"\[(\d{1,2}:\d{2}(?::\d{2})?)\]", chunk_text)
    return m.group(1) if m else "00:00"


# ── Stage A: Chunk Summarization ─────────────────────────────────────────────

def _stage_a(transcript: str) -> list[str]:
    from concurrent.futures import ThreadPoolExecutor

    chunks = _split_into_chunks(transcript)
    if not chunks:
        return []

    system = (
        "You are an expert analyst and senior meeting scribe. You will be given one segment\n"
        "of a meeting or audio recording transcript, with speaker labels and timestamps.\n"
        "Produce a detailed, high-fidelity synthesis of this segment:\n"
        "- Comprehensive coverage of main topics, narratives, arguments, and themes\n"
        "- Specific details, names, quotes, figures, context, and key insights\n"
        "- Any consensus, decisions, debates, or differing viewpoints\n"
        "- Any tasks, commitments, assignments, or next steps mentioned\n"
        "Be thorough, structured, and informative. Avoid vague summaries or cutting out important context."
    )

    def _summarize_chunk(item: tuple[int, str]) -> tuple[int, str]:
        i, chunk = item
        user = f"Transcript segment (chunk {i+1} of {len(chunks)}):\n\n{chunk}"
        return i, llm_service.chat_text(system, user)

    # Parallelize chunk summaries across up to 4 concurrent worker threads
    max_workers = min(len(chunks), 4)
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = list(executor.map(_summarize_chunk, enumerate(chunks)))

    results.sort(key=lambda x: x[0])
    summaries = [r[1] for r in results]
    log.info("Stage A: %d chunk summaries produced (parallel)", len(summaries))
    return summaries


# ── Stage B: Decision & Action Item Extraction ────────────────────────────────

def _stage_b(chunk_summaries: list[str]) -> dict:
    combined = "\n\n---\n\n".join(chunk_summaries)
    system = (
        "You are a structured extraction engine. Read the meeting synthesis below and output\n"
        "ONLY valid JSON matching the schema given. Do not include markdown code fences or any text\n"
        "outside the JSON.\n\n"
        "If no decisions were made or no action items exist (such as for stories, lectures, presentations, or general discussions), return empty arrays `[]` rather than fabricating placeholders.\n\n"
        'Schema:\n'
        '{\n'
        '  "decisions": [\n'
        '    { "decision": "string", "context": "string", "source_timestamp": "string or null" }\n'
        '  ],\n'
        '  "action_items": [\n'
        '    { "task": "string", "owner": "string or null", "deadline": "string or null",\n'
        '      "priority": "high or medium or low", "source_timestamp": "string or null" }\n'
        '  ]\n'
        '}'
    )
    user = f"Meeting synthesis notes:\n\n{combined}"
    result = llm_service.chat_json(system, user)
    log.info("Stage B: %d decisions, %d action_items", len(result.get("decisions", [])), len(result.get("action_items", [])))
    return result


# ── Stage C: Final Executive Summary ─────────────────────────────────────────

def _stage_c(chunk_summaries: list[str], extraction: dict) -> str:
    import json as _json
    combined = "\n\n".join(chunk_summaries)
    decisions_json = _json.dumps(extraction.get("decisions", []))
    action_items_json = _json.dumps(extraction.get("action_items", []))

    system = (
        "You are a world-class executive writer and senior intelligence analyst creating a comprehensive, beautifully structured summary of a recorded discussion or meeting.\n\n"
        "Your goal is to provide deep clarity, thorough insight, and full context so that anyone reading this has a complete, nuanced understanding of what transpired.\n\n"
        "Structure your output with clean, elegant Markdown:\n\n"
        "### Executive Overview\n"
        "Write 2-3 thorough, engaging paragraphs detailing the overarching purpose, context, core narratives, themes, and key conclusions of the recording.\n\n"
        "### Key Discussion Points & Insights\n"
        "Provide in-depth, organized bullet points covering each major topic, argument, story, technical detail, or debate explored during the session. Include specific names, examples, and nuances.\n\n"
        "### Key Takeaways & Decisions\n"
        "Summarize the primary conclusions, consensus, decisions, or philosophical/strategic takeaways.\n\n"
        "### Next Steps & Action Items\n"
        "If concrete tasks or follow-ups were assigned, list them with owners and timelines. If no action items were discussed, simply omit this section completely (never write 'no action items assigned').\n\n"
        "Formatting & Tone:\n"
        "- Professional, articulate, detailed, and rich in substance.\n"
        "- Do not use lazy generic summaries or artificial word count caps.\n"
        "- Do not write meta-introductions like 'This summary discusses...' — dive straight into the synthesis."
    )
    user = f"Detailed segment notes:\n{combined}\n\nExtracted decisions:\n{decisions_json}\n\nExtracted action items:\n{action_items_json}"
    return llm_service.chat_text(system, user)


# ── Stage D: Auto-Chapter Titling ─────────────────────────────────────────────

def _stage_d(chunk_summaries: list[str], segments: list[dict]) -> list[dict]:
    transcript = _build_timestamped_transcript(segments)
    chunks = _split_into_chunks(transcript)
    sb_parts = []
    for i, summary in enumerate(chunk_summaries):
        if i < len(chunks):
            ts = _extract_first_timestamp(chunks[i])
        else:
            ts = "00:00"
        sb_parts.append(f"Chunk {i+1} (starts ~{ts}):\n{summary}")
    combined = "\n\n".join(sb_parts)

    system = (
        "Given timestamped summaries from an audio recording, group them into 3-6\n"
        "coherent topical chapters. For each chapter, output a descriptive title (3-7 words)\n"
        "and its start timestamp in seconds.\n"
        "Output ONLY valid JSON matching this schema:\n"
        '{\n'
        '  "chapters": [\n'
        '    { "title": "string", "start_timestamp": "string" }\n'
        '  ]\n'
        '}'
    )
    result = llm_service.chat_json(system, combined)
    chapters = result.get("chapters", [])
    log.info("Stage D: %d chapters produced", len(chapters))
    return chapters


# ── Main pipeline entry point ─────────────────────────────────────────────────

def run_summarize_pipeline(
    segments: list[dict],
    title: Optional[str] = None,
) -> SummarizeResponse:
    transcript = _build_timestamped_transcript(segments)

    chunk_summaries = _stage_a(transcript)
    extraction = _stage_b(chunk_summaries)
    executive_summary = _stage_c(chunk_summaries, extraction)
    chapters_raw = _stage_d(chunk_summaries, segments)

    # Parse decisions
    decisions = []
    for d in extraction.get("decisions", []):
        try:
            ts = float(d["source_timestamp"]) if d.get("source_timestamp") else None
        except (ValueError, TypeError):
            ts = None
        decisions.append(DecisionOut(
            decision=d.get("decision", ""),
            context=d.get("context"),
            source_timestamp=ts,
        ))

    # Parse action items
    action_items = []
    for a in extraction.get("action_items", []):
        try:
            ts = float(a["source_timestamp"]) if a.get("source_timestamp") else None
        except (ValueError, TypeError):
            ts = None
        action_items.append(ActionItemOut(
            task=a.get("task", ""),
            owner=a.get("owner"),
            deadline=a.get("deadline"),
            priority=a.get("priority", "medium"),
            source_timestamp=ts,
        ))

    # Parse chapters
    chapters = []
    for c in chapters_raw:
        try:
            ts = float(c.get("start_timestamp", 0))
        except (ValueError, TypeError):
            ts = 0.0
        chapters.append(ChapterOut(title=c.get("title", "Chapter"), start_timestamp=ts))

    return SummarizeResponse(
        summary_markdown=executive_summary,
        decisions=decisions,
        action_items=action_items,
        chapters=chapters,
    )
