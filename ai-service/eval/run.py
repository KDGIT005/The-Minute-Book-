"""
Retrieval Evaluation Harness for "Ask Your Meetings" RAG.

Evaluates Hit@k (k=1, 3, 5), MRR (Mean Reciprocal Rank), and Not-Found Accuracy
against a labeled golden dataset.

Usage:
    python -m eval.run --base-url http://localhost:8000 --secret YOUR_SECRET --golden eval/golden_set.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx


def evaluate_retrieval(
    base_url: str,
    secret: str,
    golden_path: Path,
    output_path: Path,
    top_k: int = 5,
) -> dict[str, Any]:
    if not golden_path.exists():
        print(f"Error: Golden set not found at {golden_path}")
        print("Tip: Copy eval/golden_set.example.json to eval/golden_set.json and populate with labeled meetings.")
        sys.exit(1)

    with open(golden_path, "r", encoding="utf-8") as f:
        cases = json.load(f)

    if not isinstance(cases, list) or len(cases) == 0:
        print(f"Error: {golden_path} is empty or not a valid JSON list.")
        sys.exit(1)

    client = httpx.Client(base_url=base_url.rstrip("/"), timeout=30.0)
    headers = {"X-Internal-Secret": secret} if secret else {}

    answerable_count = 0
    hits_at_1 = 0
    hits_at_3 = 0
    hits_at_5 = 0
    rr_sum = 0.0

    unanswerable_count = 0
    correct_not_found = 0

    results_log = []

    print(f"\nRunning retrieval evaluation across {len(cases)} cases...")
    print(f"Target: {base_url} | Golden file: {golden_path}\n" + "-" * 60)

    for i, item in enumerate(cases, 1):
        question = item.get("question", "")
        answerable = item.get("answerable", True)
        expected_mid = item.get("expected_meeting_id")
        exp_start = item.get("expected_start_seconds")
        exp_end = item.get("expected_end_seconds")

        try:
            resp = client.post(
                "/v1/ask",
                json={"question": question, "top_k": top_k},
                headers=headers,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            print(f"[{i}/{len(cases)}] Error calling /v1/ask: {e}")
            results_log.append({
                "case": i,
                "question": question,
                "status": f"ERROR: {e}",
                "hit": False,
                "rank": None,
            })
            continue

        found = data.get("found", False)
        citations = data.get("citations", [])

        if not answerable:
            unanswerable_count += 1
            is_correct = (not found) or (len(citations) == 0)
            if is_correct:
                correct_not_found += 1
            status_text = "PASS (Honest Not Found)" if is_correct else "FAIL (Hallucinated answer)"
            print(f"[{i}/{len(cases)}] [Unanswerable] '{question[:45]}...' -> {status_text}")
            results_log.append({
                "case": i,
                "question": question,
                "type": "Unanswerable",
                "status": status_text,
                "hit": is_correct,
                "rank": None,
            })
        else:
            answerable_count += 1
            hit_rank = None

            for rank_idx, cit in enumerate(citations, 1):
                cit_mid = cit.get("meeting_id")
                cit_start = cit.get("start_seconds", 0.0)
                cit_end = cit.get("end_seconds", 0.0)

                mid_match = (cit_mid == expected_mid)
                time_match = True
                if exp_start is not None and exp_end is not None:
                    # Check temporal interval overlap: [cit_start, cit_end] overlaps [exp_start, exp_end]
                    time_match = not (cit_end < exp_start or cit_start > exp_end)

                if mid_match and time_match:
                    hit_rank = rank_idx
                    break

            if hit_rank is not None:
                if hit_rank <= 1:
                    hits_at_1 += 1
                if hit_rank <= 3:
                    hits_at_3 += 1
                if hit_rank <= 5:
                    hits_at_5 += 1
                rr_sum += 1.0 / hit_rank
                status_text = f"HIT (Rank {hit_rank})"
            else:
                status_text = "MISS (No overlap in top-k)"

            print(f"[{i}/{len(cases)}] [Answerable] '{question[:45]}...' -> {status_text}")
            results_log.append({
                "case": i,
                "question": question,
                "type": "Answerable",
                "status": status_text,
                "hit": hit_rank is not None,
                "rank": hit_rank,
            })

    # Summary metrics
    hit_1_rate = (hits_at_1 / answerable_count) if answerable_count else 0.0
    hit_3_rate = (hits_at_3 / answerable_count) if answerable_count else 0.0
    hit_5_rate = (hits_at_5 / answerable_count) if answerable_count else 0.0
    mrr = (rr_sum / answerable_count) if answerable_count else 0.0
    not_found_acc = (correct_not_found / unanswerable_count) if unanswerable_count else 1.0

    print("-" * 60)
    print(f"Total Cases:         {len(cases)}")
    print(f"Answerable Cases:    {answerable_count}")
    print(f"Hit@1:               {hit_1_rate:.1%}")
    print(f"Hit@3:               {hit_3_rate:.1%}")
    print(f"Hit@5:               {hit_5_rate:.1%}")
    print(f"MRR:                 {mrr:.3f}")
    print(f"Unanswerable Cases:  {unanswerable_count}")
    print(f"Not-Found Accuracy:  {not_found_acc:.1%}")
    print("-" * 60)

    # Generate Markdown Report
    output_path.parent.mkdir(parents=True, exist_ok=True)
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    md_content = f"""# Retrieval Evaluation Results

*Generated at: {now_str}*
*Target Service: `{base_url}`*
*Golden Dataset: `{golden_path.name}` ({len(cases)} items)*

## 1. Summary Metrics

| Metric | Score | Sample Count | Definition |
|---|---|---|---|
| **Hit@1** | **{hit_1_rate:.1%}** | {hits_at_1}/{answerable_count} | Correct meeting & overlapping time window ranked #1 |
| **Hit@3** | **{hit_3_rate:.1%}** | {hits_at_3}/{answerable_count} | Correct source in top 3 citations |
| **Hit@5** | **{hit_5_rate:.1%}** | {hits_at_5}/{answerable_count} | Correct source in top 5 citations |
| **MRR** | **{mrr:.3f}** | {answerable_count} | Mean Reciprocal Rank (1/rank of first hit) |
| **Not-Found Accuracy** | **{not_found_acc:.1%}** | {correct_not_found}/{unanswerable_count} | Correctly short-circuited unanswerable questions |

## 2. Test Case Breakdown

| # | Question | Type | Status | First Hit Rank |
|---|---|---|---|---|
"""
    for row in results_log:
        rank_str = str(row["rank"]) if row["rank"] is not None else "-"
        q_safe = row["question"].replace("|", "\\|")
        md_content += f"| {row['case']} | {q_safe} | {row.get('type', '-')} | {row['status']} | {rank_str} |\n"

    output_path.write_text(md_content, encoding="utf-8")
    print(f"Evaluation report written to: {output_path}")

    return {
        "hit_at_1": hit_1_rate,
        "hit_at_3": hit_3_rate,
        "hit_at_5": hit_5_rate,
        "mrr": mrr,
        "not_found_accuracy": not_found_acc,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate RAG retrieval quality (Hit@k, MRR, Not-Found Accuracy) on a golden set."
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv("AI_SERVICE_URL", "http://localhost:8000"),
        help="Base URL of the FastAPI AI service (default: http://localhost:8000 or $AI_SERVICE_URL)",
    )
    parser.add_argument(
        "--secret",
        default=os.getenv("AI_SERVICE_SECRET", ""),
        help="Internal shared secret header (default: $AI_SERVICE_SECRET)",
    )
    parser.add_argument(
        "--golden",
        default="eval/golden_set.json",
        help="Path to golden set JSON file (default: eval/golden_set.json; falls back to eval/golden_set.example.json if missing)",
    )
    parser.add_argument(
        "--output",
        default="eval/results.md",
        help="Path to output markdown report (default: eval/results.md)",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Number of citations to retrieve per question (default: 5)",
    )

    args = parser.parse_args()

    golden_path = Path(args.golden)
    if not golden_path.exists() and golden_path.name == "golden_set.json":
        example_fallback = golden_path.parent / "golden_set.example.json"
        if example_fallback.exists():
            print(f"Note: '{golden_path}' not found; using '{example_fallback}' as fallback.")
            golden_path = example_fallback

    evaluate_retrieval(
        base_url=args.base_url,
        secret=args.secret,
        golden_path=golden_path,
        output_path=Path(args.output),
        top_k=args.top_k,
    )


if __name__ == "__main__":
    main()
