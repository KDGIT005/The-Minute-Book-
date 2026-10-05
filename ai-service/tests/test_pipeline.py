"""
Tests for the migrated AI pipeline:
- /v1/transcribe (Whisper ASR)
- /v1/summarize (4-stage LLaMA chain)
Uses unittest.mock to mock Groq API calls without network traffic.
"""

from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)
VALID_HEADERS = {"X-Internal-Secret": "test-secret-123"}


@patch("app.services.pipeline.asr.httpx.Client")
def test_transcribe_endpoint(mock_client_cls):
    """POST /v1/transcribe calls Groq Whisper and maps segment responses."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "text": "Welcome everyone to the meeting.",
        "duration": 42.5,
        "language": "en",
        "segments": [
            {"start": 0.0, "end": 5.2, "text": "Welcome everyone to the meeting."}
        ],
    }

    mock_client = MagicMock()
    mock_client.post.return_value = mock_resp
    mock_client_cls.return_value.__enter__.return_value = mock_client

    files = {"file": ("test.mp3", b"fake-audio-bytes", "audio/mpeg")}
    resp = client.post(
        "/v1/transcribe",
        files=files,
        data={"title": "Sprint Review"},
        headers=VALID_HEADERS,
    )

    assert resp.status_code == 200
    data = resp.json()
    assert data["duration_seconds"] == 42
    assert data["language"] == "en"
    assert len(data["segments"]) == 1
    assert data["segments"][0]["start"] == 0.0
    assert data["segments"][0]["text"] == "Welcome everyone to the meeting."


def test_transcribe_empty_file_rejected():
    """Empty audio file upload must return 422."""
    files = {"file": ("empty.mp3", b"", "audio/mpeg")}
    resp = client.post("/v1/transcribe", files=files, headers=VALID_HEADERS)
    assert resp.status_code == 422


@patch("app.services.llm.chat_text")
@patch("app.services.llm.chat_json")
def test_summarize_4_stage_pipeline(mock_chat_json, mock_chat_text):
    """POST /v1/summarize executes Stages A, B, C, D and returns expected schema."""
    # Stage A chunk summary & Stage C executive summary
    mock_chat_text.side_effect = [
        "Stage A: Team discussed roadmap and delivery goals.",  # Stage A
        "# Executive Summary\nThe team met to discuss Q3 roadmap delivery.",  # Stage C
    ]

    # Stage B entity extraction & Stage D chapters
    mock_chat_json.side_effect = [
        {
            "decisions": [
                {
                    "decision": "Adopt PostgreSQL for analytics storage.",
                    "context": "Evaluated Mongo vs Postgres",
                    "source_timestamp": 15.5,
                }
            ],
            "action_items": [
                {
                    "task": "Set up staging database",
                    "owner": "David",
                    "deadline": "Friday",
                    "priority": "high",
                    "source_timestamp": 22.0,
                }
            ],
        },
        {
            "chapters": [
                {
                    "title": "Q3 Roadmap Discussion",
                    "start_timestamp": 0.0,
                }
            ]
        },
    ]

    segments = [
        {"start": 0.0, "end": 30.0, "text": "We should adopt PostgreSQL for analytics.", "speaker": "Alex"},
        {"start": 30.0, "end": 60.0, "text": "Agreed, David can set up staging by Friday.", "speaker": "Sarah"},
    ]

    resp = client.post(
        "/v1/summarize",
        json={"title": "Tech Architecture Sync", "segments": segments},
        headers=VALID_HEADERS,
    )

    assert resp.status_code == 200
    data = resp.json()
    assert "Executive Summary" in data["summary_markdown"]
    assert len(data["decisions"]) == 1
    assert data["decisions"][0]["decision"] == "Adopt PostgreSQL for analytics storage."
    assert len(data["action_items"]) == 1
    assert data["action_items"][0]["owner"] == "David"
    assert len(data["chapters"]) == 1
    assert data["chapters"][0]["title"] == "Q3 Roadmap Discussion"
