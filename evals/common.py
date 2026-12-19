"""Shared eval setup.

Import this module BEFORE anything from app/, services/, retrieval/ etc.
It points the app at a separate Qdrant collection so eval runs never read
or write the real `medical_knowledge` collection.
"""

import json
import os
import re
from datetime import datetime
from pathlib import Path

EVAL_COLLECTION = "health_eval"

# load_dotenv() in app/core/config.py does not override variables that are
# already set, so this wins over the value in .env.
os.environ["COLLECTION_NAME"] = EVAL_COLLECTION

EVAL_DIR = Path(__file__).resolve().parent
DATA_DIR = EVAL_DIR / "data"
REPORTS_DIR = DATA_DIR / "reports"
QUESTIONS_FILE = DATA_DIR / "questions.jsonl"
MANIFEST_FILE = DATA_DIR / "manifest.json"
RESULTS_DIR = EVAL_DIR / "results"


def assert_eval_collection():
    """Fail loudly if the app config is not pointing at the eval collection."""
    from app.core.config import COLLECTION_NAME

    if COLLECTION_NAME != EVAL_COLLECTION:
        raise RuntimeError(
            f"COLLECTION_NAME is {COLLECTION_NAME!r}, expected "
            f"{EVAL_COLLECTION!r}. Import evals.common before app modules."
        )


def load_questions():
    with open(QUESTIONS_FILE, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def normalize(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def is_gold(chunk_text, chunk_page, chunk_file, question):
    """A chunk is gold if it comes from the question's report, sits on one of
    the gold pages, and contains any of the gold strings."""
    if chunk_file != question["report"]:
        return False
    if chunk_page not in question["gold_pages"]:
        return False
    text = normalize(chunk_text)
    return any(normalize(g) in text for g in question["gold_text"])


def new_run_dir(label):
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    run_dir = RESULTS_DIR / f"{stamp}_{label}"
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir
