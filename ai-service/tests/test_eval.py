"""
Tests for the retrieval evaluation harness (eval/run.py).
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from eval.run import evaluate_retrieval


@patch("eval.run.httpx.Client")
def test_evaluate_retrieval_metrics(mock_client_cls, tmp_path):
    golden_file = tmp_path / "golden_test.json"
    output_file = tmp_path / "results_test.md"

    cases = [
        # Case 1: Answerable, hit at rank 1
        {
            "question": "What database was chosen?",
            "expected_meeting_id": "mid-1",
            "expected_start_seconds": 10.0,
            "expected_end_seconds": 30.0,
            "answerable": True,
        },
        # Case 2: Answerable, hit at rank 2
        {
            "question": "Who owns redis setup?",
            "expected_meeting_id": "mid-2",
            "expected_start_seconds": 50.0,
            "expected_end_seconds": 70.0,
            "answerable": True,
        },
        # Case 3: Answerable, miss
        {
            "question": "What is the sprint goal?",
            "expected_meeting_id": "mid-3",
            "expected_start_seconds": 100.0,
            "expected_end_seconds": 120.0,
            "answerable": True,
        },
        # Case 4: Unanswerable, successfully not found
        {
            "question": "Mars mission budget?",
            "expected_meeting_id": None,
            "expected_start_seconds": None,
            "expected_end_seconds": None,
            "answerable": False,
        },
        # Case 5: Unanswerable, incorrectly hallucinated answer
        {
            "question": "Secret sauce recipe?",
            "expected_meeting_id": None,
            "expected_start_seconds": None,
            "expected_end_seconds": None,
            "answerable": False,
        },
    ]
    golden_file.write_text(json.dumps(cases), encoding="utf-8")

    # Mock client responses
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client

    def mock_post(url, **kwargs):
        payload = kwargs.get("json", {})
        q = payload.get("question", "")
        m_resp = MagicMock()
        m_resp.status_code = 200

        if "database" in q:
            m_resp.json.return_value = {
                "found": True,
                "citations": [
                    {"meeting_id": "mid-1", "start_seconds": 12.0, "end_seconds": 25.0}
                ],
            }
        elif "redis" in q:
            m_resp.json.return_value = {
                "found": True,
                "citations": [
                    {"meeting_id": "other-mid", "start_seconds": 0.0, "end_seconds": 10.0},
                    {"meeting_id": "mid-2", "start_seconds": 52.0, "end_seconds": 65.0},
                ],
            }
        elif "sprint" in q:
            m_resp.json.return_value = {
                "found": True,
                "citations": [
                    {"meeting_id": "unrelated", "start_seconds": 0.0, "end_seconds": 10.0}
                ],
            }
        elif "Mars" in q:
            m_resp.json.return_value = {
                "found": False,
                "citations": [],
            }
        elif "sauce" in q:
            m_resp.json.return_value = {
                "found": True,
                "citations": [
                    {"meeting_id": "random", "start_seconds": 5.0, "end_seconds": 10.0}
                ],
            }
        return m_resp

    mock_client.post.side_effect = mock_post

    metrics = evaluate_retrieval(
        base_url="http://localhost:8000",
        secret="test-secret",
        golden_path=golden_file,
        output_path=output_file,
        top_k=5,
    )

    # 3 answerable cases:
    # case 1: rank 1 hit
    # case 2: rank 2 hit
    # case 3: miss
    # Hit@1: 1/3 (33.3%)
    # Hit@3: 2/3 (66.7%)
    # Hit@5: 2/3 (66.7%)
    # MRR: (1/1 + 1/2 + 0) / 3 = 1.5 / 3 = 0.5
    assert abs(metrics["hit_at_1"] - 1 / 3) < 0.01
    assert abs(metrics["hit_at_3"] - 2 / 3) < 0.01
    assert abs(metrics["hit_at_5"] - 2 / 3) < 0.01
    assert abs(metrics["mrr"] - 0.5) < 0.01

    # 2 unanswerable cases:
    # case 4: correct not found
    # case 5: hallucinated
    # Not found accuracy: 1/2 (50.0%)
    assert abs(metrics["not_found_accuracy"] - 0.5) < 0.01

    # Verify markdown report generated
    assert output_file.exists()
    content = output_file.read_text(encoding="utf-8")
    assert "# Retrieval Evaluation Results" in content
    assert "Hit@1" in content
    assert "MRR" in content
