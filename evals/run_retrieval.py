"""Retrieval eval: Recall@5, MRR and empty rate.

    python -m evals.run_retrieval --label baseline

Scores what the app actually serves: Retriever.retrieve(question, session_id),
the chunks the LLM would see. Only questions with gold_text are scored.

Also reports one diagnostic: recall of the same global top-5 with the 0.4
score threshold removed, to separate threshold losses from filter losses.

Writes evals/results/<timestamp>_<label>/retrieval.jsonl and summary.json.
"""

import argparse
import json
from collections import defaultdict

from evals.common import (  # sets COLLECTION_NAME first
    assert_eval_collection, is_gold, load_questions, new_run_dir,
)

assert_eval_collection()

from app.core.config import COLLECTION_NAME  # noqa: E402
from retrieval.retriever import Retriever  # noqa: E402

K = 5


def first_gold_rank(chunks, question):
    for rank, c in enumerate(chunks, start=1):
        if is_gold(c["text"], c["page"], c["file_name"], question):
            return rank
    return None


def no_threshold_chunks(retriever, question):
    """Same global top-K query as the app, session filter applied afterwards,
    but without the score threshold."""
    vector = retriever.embedding_service.generate_embeddings(
        [question["question"]])[0]
    points = retriever.qdrant_service.client.query_points(
        collection_name=COLLECTION_NAME, query=vector, limit=K).points
    return [
        {"text": p.payload["text"], "page": p.payload["page"],
         "file_name": p.payload["file_name"], "score": p.score}
        for p in points if p.payload["session_id"] == question["session_id"]
    ]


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

    questions = [q for q in load_questions() if q["gold_text"]]
    retriever = Retriever()
    rows = []

    for q in questions:
        served = retriever.retrieve(q["question"], q["session_id"], limit=K)
        diag = no_threshold_chunks(retriever, q)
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

    by_type = defaultdict(list)
    for r in rows:
        by_type[r["type"]].append(r)

    summary = {
        "label": args.label,
        "collection": COLLECTION_NAME,
        "k": K,
        "overall": summarize(rows),
        "by_type": {t: summarize(rs) for t, rs in sorted(by_type.items())},
    }

    run_dir = new_run_dir(args.label)
    with open(run_dir / "retrieval.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    (run_dir / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")

    cols = ["n", "recall_at_5", "mrr", "empty_rate", "recall_no_threshold"]
    print(f"\nRetrieval eval: {args.label}  (k={K}, {COLLECTION_NAME})\n")
    print(f"{'type':<18}" + "".join(f"{c:>21}" for c in cols))
    for name, s in [*summary["by_type"].items(), ("OVERALL", summary["overall"])]:
        print(f"{name:<18}" + "".join(f"{s[c]:>21}" for c in cols))
    print(f"\nPer-question detail: {run_dir / 'retrieval.jsonl'}")


if __name__ == "__main__":
    main()
