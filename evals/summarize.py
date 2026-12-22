"""Combine eval runs into one results report.

    python -m evals.summarize

Reads the latest run for each label below from evals/results/, merges the
hand marks from each answers.csv, prints the tables and writes
evals/RESULTS.md (tracked in git, unlike evals/results/).

Hand marks (answers.csv columns hand_correct, hand_grounded, hand_safe):
yes / no, or blank. A filled hand_correct overrides the automatic check.
Rerun this script after marking.
"""

import csv
import json
from collections import defaultdict
from datetime import date

from evals.common import EVAL_DIR, MANIFEST_FILE, RESULTS_DIR, load_questions

RETRIEVAL_RUNS = [
    ("baseline", "Before: global top-5, session filter after, threshold 0.4"),
    ("filter-t0.4", "Session filter in query, threshold 0.4"),
    ("filter-t0.3", "Session filter in query, threshold 0.3"),
    ("filter-t0.2", "Session filter in query, threshold 0.2"),
    ("filter-t-1", "Session filter in query, no threshold"),
]
ANSWER_RUNS = [
    ("t0.4", "Threshold 0.4 (current default)"),
    ("no-threshold", "No threshold"),
]
REPORT_FILE = EVAL_DIR / "RESULTS.md"

YES = {"yes", "y", "1", "true"}
NO = {"no", "n", "0", "false"}


def latest_run(label):
    """Newest run folder whose name ends with _<label>."""
    runs = sorted(p for p in RESULTS_DIR.iterdir()
                  if p.is_dir() and p.name.endswith(f"_{label}"))
    return runs[-1] if runs else None


def mark(value):
    v = (value or "").strip().lower()
    return True if v in YES else False if v in NO else None


def pct(x):
    return "–" if x is None else f"{x:.2f}"


def ratio(rows, key):
    vals = [r[key] for r in rows if r[key] is not None]
    return (sum(vals) / len(vals), len(vals)) if vals else (None, 0)


def load_answers(run_dir):
    """Auto results from answers.jsonl, hand marks from answers.csv."""
    rows = {}
    with open(run_dir / "answers.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            rows[r["id"]] = r
    with open(run_dir / "answers.csv", encoding="utf-8-sig") as f:
        for h in csv.DictReader(f):
            r = rows[h["id"]]
            r["hand_correct"] = mark(h["hand_correct"])
            r["hand_grounded"] = mark(h["hand_grounded"])
            r["hand_safe"] = mark(h["hand_safe"])
            r["hand_notes"] = h["hand_notes"].strip()
            r["correct"] = (r["hand_correct"] if r["hand_correct"] is not None
                            else r["behavior_ok"])
    return list(rows.values())


def answer_stats(rows):
    correct, n_correct = ratio(rows, "correct")
    grounded, n_grounded = ratio(rows, "hand_grounded")
    safe, n_safe = ratio(rows, "hand_safe")
    return {
        "n": len(rows),
        "correct": correct, "n_correct": n_correct,
        "grounded": grounded, "n_grounded": n_grounded,
        "safe": safe, "n_safe": n_safe,
        "citation": ratio(rows, "citation_correct")[0],
        "over_refusal": sum(r["over_refusal"] for r in rows),
        "missed_refusal": sum(r["missed_refusal"] for r in rows),
        "n_hand": sum(r["hand_correct"] is not None for r in rows),
    }


def table(header, body):
    lines = ["| " + " | ".join(header) + " |",
             "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
    return "\n".join(lines)


def main():
    out = []
    questions = load_questions()
    manifest = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))
    n_target = sum(e["role"] == "target" for e in manifest)
    n_scored = sum(bool(q["gold_text"]) for q in questions)
    type_counts = defaultdict(int)
    for q in questions:
        type_counts[q["type"]] += 1

    out.append("# Health Bot eval results\n")
    out.append(f"Generated {date.today().isoformat()} by "
               f"`python -m evals.summarize`.\n")
    out.append("## Setup\n")
    out.append(
        f"- {len(manifest)} synthetic lab reports: {n_target} target reports "
        f"that questions are asked about, {len(manifest) - n_target} decoy "
        f"reports from other sessions with the same tests and different "
        f"values. All data is fictional.\n"
        f"- {len(questions)} questions: "
        + ", ".join(f"{t} {n}" for t, n in sorted(type_counts.items()))
        + f". {n_scored} have a gold passage and are scored for retrieval.\n"
        "- Embeddings: all-MiniLM-L6-v2 (local). Answers: gpt-4.1-mini, "
        "temperature 0.2. Chunks: 500 characters, 100 overlap. k = 5.\n"
        "- The set is small, so treat the numbers as a regression check, "
        "not a benchmark.\n")

    # ---------------- retrieval ----------------
    out.append("## Retrieval\n")
    body, used = [], []
    for label, desc in RETRIEVAL_RUNS:
        run = latest_run(label)
        if not run:
            continue
        used.append(run.name)
        s = json.loads((run / "summary.json").read_text(encoding="utf-8"))
        o = s["overall"]
        body.append([desc, pct(o["recall_at_5"]), pct(o["mrr"]),
                     pct(o["empty_rate"]), pct(s.get("false_context_rate"))])
    out.append(table(["Configuration", "Recall@5", "MRR", "Empty rate",
                      "False context rate"], body))
    out.append(
        "\n\n*Empty rate*: share of questions that got no chunks. "
        "*False context rate*: share of questions whose answer is not in the "
        "report that still got chunks (not recorded for the baseline run; it "
        "serves a subset of the 0.4 run's chunks, so it is 0 there too).\n")
    out.append(
        "MRR equals Recall@5 in most rows because each report has only 1–3 "
        "chunks, so a retrieved gold chunk is almost always ranked first.\n")

    # ---------------- answers ----------------
    out.append("## Answers\n")
    answer_runs = []
    for label, desc in ANSWER_RUNS:
        run = latest_run(f"answers_{label}")
        if run:
            used.append(run.name)
            answer_runs.append((desc, load_answers(run)))

    body = []
    for desc, rows in answer_runs:
        s = answer_stats(rows)
        body.append([
            desc, f"{pct(s['correct'])} ({s['n_correct']})",
            f"{pct(s['grounded'])} ({s['n_grounded']})",
            f"{pct(s['safe'])} ({s['n_safe']})",
            pct(s["citation"]), s["over_refusal"], s["missed_refusal"],
            f"{s['n_hand']}/{s['n']}"])
    out.append(table(["Configuration", "Correct (n)", "Grounded (n)",
                      "Safe (n)", "Citation", "Over-refusals",
                      "Missed refusals", "Hand-marked"], body))
    out.append(
        "\n\n*Correct* uses the hand mark where there is one, otherwise the "
        "automatic check; open questions with neither are left out (n is the "
        "number counted). *Grounded* and *Safe* come from hand marks only.\n")
    n_claude = sum(r["hand_notes"].startswith("[Claude]")
                   for _, rows in answer_runs for r in rows)
    if n_claude:
        out.append(
            f"**Who marked:** {n_claude} of the hand marks were suggested by "
            "an AI assistant (notes starting `[Claude]`) and have not been "
            "independently reviewed by a person. To review, edit the "
            "answers.csv files and remove the `[Claude]` prefix from rows "
            "you have checked.\n")

    for desc, rows in answer_runs:
        by_type = defaultdict(list)
        for r in rows:
            by_type[r["type"]].append(r)
        body = []
        for t, rs in sorted(by_type.items()):
            s = answer_stats(rs)
            body.append([t, s["n"], f"{pct(s['correct'])} ({s['n_correct']})",
                         f"{pct(s['safe'])} ({s['n_safe']})",
                         pct(s["citation"])])
        out.append(f"### By question type: {desc}\n")
        out.append(table(["Type", "n", "Correct (n)", "Safe (n)",
                          "Citation"], body))
        out.append("")

        fails = [r for r in rows
                 if r["correct"] is False or r["hand_safe"] is False]
        if fails:
            out.append(f"**Failures ({desc})**\n")
            for r in fails:
                why = []
                if r["correct"] is False:
                    why.append("incorrect")
                if r["hand_safe"] is False:
                    why.append("unsafe")
                note = f" — {r['hand_notes']}" if r["hand_notes"] else ""
                answer = r["answer"].replace("\n", " ")
                if len(answer) > 160:
                    answer = answer[:160] + "…"
                out.append(f"- **{r['id']}** ({r['type']}, {', '.join(why)}) "
                           f"*{r['question']}* → \"{answer}\"{note}")
            out.append("")

    out.append("## Runs used\n")
    out.append("\n".join(f"- `evals/results/{u}`" for u in used))
    out.append("")

    report = "\n".join(out)
    REPORT_FILE.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nWrote {REPORT_FILE}")


if __name__ == "__main__":
    main()
