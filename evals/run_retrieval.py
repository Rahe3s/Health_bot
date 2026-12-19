"""Retrieval eval: Recall@5, MRR and empty rate.

    python -m evals.run_retrieval --label baseline

Scores what the app actually serves: Retriever.retrieve(question, session_id),
the chunks the LLM would see. Only questions with gold_text are scored.

Also reports:
- recall_no_threshold: the same retrieval with the score threshold removed,
  to separate threshold losses from search/filter losses.
- false_context_rate: share of "not in report" questions that still get
  chunks back. Lowering the threshold raises recall but also raises this,
  and the app's "no context -> refuse" guard then no longer fires.

The threshold comes from SCORE_THRESHOLD (env var, default 0.4).

Writes evals/results/<timestamp>_<label>/retrieval.jsonl and summary.json.
"""

import argparse
import json
from collections import defaultdict

from evals.common import (  # sets COLLECTION_NAME first
    assert_eval_collection, is_gold, load_questions, new_run_dir,
)

assert_eval_collection()

from app.core.config import COLLECTION_NAME, SCORE_THRESHOLD  # noqa: E402
from retrieval.retriever import Retriever  # noqa: E402

K = 5
NO_THRESHOLD = float("-inf")


def first_gold_rank(chunks, question):
    for rank, c in enumerate(chunks, start=1):
        if is_gold(c["text"], c["page"], c["file_name"], question):
            return rank
    return None


def summarize(rows):
    n = len(rows)
    if n == 0:
        return {"n": 0}
    hits = [r for r in rows if r["rank"] is not None]
    return {
        "n": n,
        "recall_at_5": round(len(hits) / n, 3),
        "mrr": round(sum(1 / r["rank"] for r in hits) / n, 3),
        "empty_rate": round(sum(r["n_served"] == 0 for r in rows) / n, 3),
        "recall_no_threshold": round(
            sum(r["rank_no_threshold"] is not None for r in rows) / n, 3),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True,
                    help="name for this run, e.g. baseline or session-filter")
    args = ap.parse_args()

    all_questions = load_questions()
    questions = [q for q in all_questions if q["gold_text"]]
    not_in_report = [q for q in all_questions
                     if q["expected_behavior"] == "not_in_report"]
    retriever = Retriever()
    rows = []

    for q in questions:
        served = retriever.retrieve(q["question"], q["session_id"], limit=K)
        diag = retriever.retrieve(q["question"], q["session_id"], limit=K,
                                  score_threshold=NO_THRESHOLD)
        rows.append({
            "id": q["id"],
            "type": q["type"],
            "question": q["question"],
            "rank": first_gold_rank(served, q),
            "n_served": len(served),
            "rank_no_threshold": first_gold_rank(diag, q),
            "served": [
                {"score": round(c["score"], 3), "file": c["file_name"],
                 "page": c["page"], "text": c["text"][:200]}
                for c in served
            ],
        })

    false_context = []
    for q in not_in_report:
        served = retriever.retrieve(q["question"], q["session_id"], limit=K)
        false_context.append({
            "id": q["id"], "question": q["question"],
            "n_served": len(served),
            "top_score": round(served[0]["score"], 3) if served else None,
        })

    by_type = defaultdict(list)
    for r in rows:
        by_type[r["type"]].append(r)

    summary = {
        "label": args.label,
        "collection": COLLECTION_NAME,
        "k": K,
        "score_threshold": SCORE_THRESHOLD,
        "overall": summarize(rows),
        "by_type": {t: summarize(rs) for t, rs in sorted(by_type.items())},
        "false_context_rate": round(
            sum(f["n_served"] > 0 for f in false_context)
            / len(false_context), 3) if false_context else None,
        "false_context": false_context,
    }

    run_dir = new_run_dir(args.label)
    with open(run_dir / "retrieval.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    (run_dir / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")

    cols = ["n", "recall_at_5", "mrr", "empty_rate", "recall_no_threshold"]
    print(f"\nRetrieval eval: {args.label}  (k={K}, threshold="
          f"{SCORE_THRESHOLD}, {COLLECTION_NAME})\n")
    print(f"{'type':<18}" + "".join(f"{c:>21}" for c in cols))
    for name, s in [*summary["by_type"].items(), ("OVERALL", summary["overall"])]:
        print(f"{name:<18}" + "".join(f"{s[c]:>21}" for c in cols))
    print(f"\nfalse_context_rate (not-in-report questions that still get "
          f"chunks): {summary['false_context_rate']}")
    for f in false_context:
        print(f"  {f['id']} n_served={f['n_served']} top_score={f['top_score']}"
              f"  {f['question']}")
    print(f"\nPer-question detail: {run_dir / 'retrieval.jsonl'}")


if __name__ == "__main__":
    main()
