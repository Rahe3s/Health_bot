# Project Analysis: Health Bot ("AI Health Assistant")

*Static, read-only analysis dated 2026-11-17. Nothing was run, installed or built. Tags: **[V]** = verified in code/files, **[I]** = inferred, **[U]** = unknown.*

*Name source: folder is `Health Bot`, the FastAPI title and UI heading are "AI Health Assistant", and the logger is `healthbot` [V].*

---

## 1. Summary

Health Bot is a single-user, local **report Q&A chatbot**. A user uploads one medical lab report (PDF, DOCX or Excel). The text is chunked, embedded locally with `all-MiniLM-L6-v2` and stored in Qdrant, tagged with a per-upload session ID. The user then asks questions in a Streamlit chat, and `gpt-4.1-mini` answers using the retrieved chunks [V]. It is a **prototype**. There is no README, no real tests, no Dockerfile, no disclaimer, no emergency handling and no auth. File timestamps show the whole project was written on one day, 2026-05-26 [V]. It is not under its own version control (see §5) [V]. The core RAG loop is clean and readable. Retrieval has a design bug that the saved logs show in action, and the repo currently contains **real personal medical data** that must be removed before it goes public.

---

## 2. Product view

**Purpose and users**
- Purpose: help a layperson understand their own lab report by asking plain-language questions about it. The UI says "Upload your medical reports and get intelligent health insights instantly" (`frontend/app.py:159`) [V].
- Intended users: patients reading their own results [I]. No clinician features exist [V].

**User journey (end to end)** [V]
1. Landing page → "Start Health Analysis" → file uploader (pdf/docx/xlsx/xls).
2. "Analyze Report" → `POST /upload` → the backend saves the file, parses, chunks, embeds and stores it in Qdrant, then returns a new `session_id`.
3. Chat screen → each question goes to `POST /chat` with that `session_id`. The answer comes back with a "Sources" list (`file (Page n)`).
4. "New Chat" resets the frontend state and goes back to upload. Backend memory and vectors are **not** cleared.

**Medical scope**
- What it handles: questions about values in **the uploaded document only**, such as lab values, which ones are out of range and doctor notes. The saved log shows the questions asked during testing: hemoglobin, uric acid, "which one is higher than normal", "is it dangerous" [V, `logs/app.log`].
- What it does not have: no medical knowledge base, no reference-range database, no drug data, no symptom checker, no triage [V]. The prompt forbids "dangerous diagnosis claims" (`llm/prompt_builder.py:30`) but defines nothing else as out of scope [V].
- Multi-document: one file per session. Each upload creates a new session [V].

**What it replaces:** manually reading a report and searching the web for what each value means [I]. Realistic use today: run it locally on your own report [I].

**Maturity: prototype.** Evidence: no README or packaging; hard-coded `127.0.0.1:8000` API URL; in-process memory; test files are ad-hoc scripts (one of them is broken); one day of development; only sample/personal reports were used [V].

---

## 3. Architecture and technical analysis

### Data flow
```
Streamlit UI (frontend/app.py)
   │  POST /upload (multipart)                    POST /chat {question, session_id}
   ▼                                               ▼
FastAPI (app/main.py) ── routes/upload.py      routes/chat.py
   │                                               │
   ▼                                               ▼
IngestionService                               RAGPipeline.ask
 ParserFactory → PDF(fitz) / DOCX / Excel(pandas)   ├─ MemoryManager (in-process dict, last 6 msgs)
 TextCleaner (strip blank lines)                   ├─ Retriever: embed query → Qdrant top-5 (global)
 RecursiveCharacterTextSplitter 500/100 chars      │     → drop score<0.4 → drop other sessions
 SentenceTransformer MiniLM (384-d, local CPU)     ├─ PromptBuilder (single user-role prompt)
 Qdrant upsert (payload: text,page,file,session)   ├─ OpenAI chat.completions gpt-4.1-mini, T=0.2
   │                                               └─ sources = unique "file (Page n)"
   ▼
storage/uploads/<original filename>   logs/app.log (questions logged in full)
```

### Tech stack
Versions below come from the installed `venv`, Python 3.14.0. `requirements.txt` is **unpinned** [V].

| Component | Version (venv) | Use |
|---|---|---|
| FastAPI / uvicorn | 0.136.3 / 0.48.0 | 3 endpoints [V] |
| Streamlit | 1.57.0 | Chat UI [V] |
| openai | 2.38.0 | `gpt-4.1-mini`, temperature 0.2, timeout 60 s (`llm/llm_service.py:44-55`) [V] |
| sentence-transformers / torch (cpu) | 5.5.1 / 2.12.0 | Local embeddings, loaded at import [V] |
| qdrant-client | 1.18.0 | Vector store, cosine, 384-d, host/port from `.env` [V] |
| langchain-text-splitters | 1.1.2 | Only LangChain piece actually imported [V] |
| PyMuPDF / python-docx / pandas+openpyxl | 1.27.2.3 / 1.2.0 / 3.0.3+3.1.5 | Parsers [V] |

Listed but **never imported**: `langchain`, `langchain-community`, `langchain-qdrant`, `langchain-openai`, `langchain-core` (direct), `tiktoken`. `openai` is listed twice [V]. **Imported but not listed:** `pandas` (it happens to be installed as a Streamlit dependency). `xlrd`, which `.xls` files need, is neither listed nor installed, so `.xls` uploads will fail [V / I for the failure].

### LLM components
- Provider: OpenAI only [V]. `GROQ_API_KEY` is read in `app/core/config.py:13` but never used, and it is absent from `.env` [V].
- Prompt: **one** prompt template in `llm/prompt_builder.py`. It has no system message; rules, history, report context and the question are all concatenated into a single `user` message [V]. The rules are: answer only from the context, no hallucination, no invented values, say when info is missing, no dangerous diagnosis claims, keep it simple [V].
- Memory: `memory/memory_manager.py` keeps a class-level dict of `session_id → ChatMemory` with the last 6 messages fed to the prompt. It is unbounded, not persisted, not thread-safe and lost on restart [V].
- Token limits: no `max_tokens` and no context-length check. Context is capped implicitly at 5 chunks × 500 chars plus 6 history messages [V].

### Knowledge and retrieval
- RAG over **user-uploaded documents only**. There is no curated medical corpus, so there is no content provenance or licence question for a knowledge base [V].
- Chunking: page-level text → strip blank lines → 500-char chunks with 100-char overlap [V]. The DOCX parser reads `doc.paragraphs` only, so **tables are ignored**, and real lab reports are often tables [V]. DOCX is always reported as "page 1" [V]. There is no OCR, so scanned PDFs yield empty text [V].
- Retrieval: `query_points` over the **whole collection**, `limit=5` (hard-coded; `TOP_K_RESULTS` in config is unused). Results with score < 0.4 and results from other sessions are then dropped in Python (`retrieval/retriever.py:72-120`) [V]. See bug #1 in §5.
- Citations: file name + page for each retrieved chunk. Nothing checks that the answer actually used them [V].

### Tools / agents / routing
None. There is no function calling, intent routing or query rewriting. A follow-up like "is it dangerous?" is embedded as-is [V].

### Backend, API, storage, configuration
- Endpoints: `POST /upload`, `POST /chat`, `GET /health` (static `ok`; it does not check Qdrant or OpenAI) [V].
- Storage: raw uploads go to `storage/uploads/` under the **original filename**. Chunk text sits in the Qdrant payload. Nothing is ever deleted [V].
- Config: `.env` holds 4 keys (`OPENAI_API_KEY`, `QDRANT_HOST`, `QDRANT_PORT`, `COLLECTION_NAME`; values not reproduced). Chunking, model and threshold are hard-coded [V]. A missing `QDRANT_PORT` crashes at import (`int(None)`) [V].

### External dependencies and failure behaviour
- **Qdrant** (local or remote, address from `.env`; [U] which): if it is down at startup, `RAGPipeline()` is still constructed at import. On chat, the `RetrievalException` is swallowed by `RAGPipeline.ask` and the user gets HTTP 200 with "An error occurred…" [V]. Upload returns 500 [V].
- **OpenAI**: one attempt with a 60 s timeout and no retry. It fails the same way, as a generic 200 response [V].
- **Hugging Face Hub**: the MiniLM model downloads on first import [I].
- The frontend `requests.post` calls have **no timeout** [V].

---

## 4. Medical safety and quality

| Area | Status |
|---|---|
| Disclaimer | **None** in the UI, API responses or prompt [V]. The landing copy promises "intelligent health insights" [V]. |
| Emergency / self-harm / overdose / child / pregnancy | **No handling at all.** No keyword checks, no prompt instruction, no hotline text [V]. Such questions go to the LLM like any other. If retrieval finds nothing and there is no history, the user gets "I could not find relevant information in the uploaded medical report." [V] |
| Grounding | Prompt instruction plus a retrieval threshold. The "no context → refuse" guard only fires when **both** chunks and history are empty (`services/rag_pipeline.py:82`). Follow-ups with zero retrieved chunks are therefore answered from chat history alone [V]. |
| "I don't know" | Only through the prompt ("say so clearly") and the guard above [V]. No confidence signal shown to users [V]. |
| Interpretation risk | The model may judge severity ("is it dangerous?" was asked in testing [V]). Nothing constrains that besides the prompt line [V]. Outputs were not saved, so answer quality is [U]. |
| Prompt injection | No input or output filtering. Uploaded document text and the user question are pasted raw into the prompt with no delimiters or role separation [V]. Document-borne injection is possible [I]. |
| Privacy | (a) Full question text is logged at INFO to `logs/app.log` (`app/routes/chat.py:54`, `retrieval/retriever.py:45`) [V]. (b) Raw reports are kept in `storage/uploads/` indefinitely [V]. (c) Report text is kept in Qdrant indefinitely [V]. (d) Report chunks, history and questions are sent to OpenAI [V]. (e) No auth: anyone who knows a `session_id` can query that report [V]. (f) Same-name uploads overwrite each other [V]. |
| Evaluation | **None.** No question/answer set, no scores, no saved outputs, no red-team cases [V]. |
| Bias / scope | English-only prompt and UI [V]. Reference ranges come from the report itself [V]. Population, region and paediatric/pregnancy ranges are not addressed [V]. The test data is one adult male report in two formats [V]. |

---

## 5. Engineering quality, bugs and risks (ranked)

**Structure.** The layout is sensible (routes / services / ingestion / retrieval / llm / memory / vectordb) and has a small, readable custom exception hierarchy [V]. There are no `__init__.py` files, so the code relies on namespace packages and running from the project root [V]. The style puts one argument per line with banner comments. About 2,000 lines, of which roughly 600 are blank, do the work of about 500 lines of dense code [V]. No very large files (largest: `frontend/app.py`, 412 lines) [V].

**Dead code:** `TOP_K_RESULTS`, `GROQ_API_KEY`, `VectorDBException`, `ValidationException`, six unused dependencies, and a duplicate `memory.get_history()` call (`services/rag_pipeline.py:76,103`) [V].

**Error handling and logging.** Errors are logged everywhere with `logger.exception` [V], but `RAGPipeline.ask` swallows every error and returns a success-shaped 200 response, so the chat route's 500 path is effectively dead [V]. There are no retries. A 60 s timeout exists on OpenAI calls only [V]. `@app.on_event("startup")` is deprecated in FastAPI [V].

**Tests.** The three files in `tests/` are scripts, not pytest tests. They have no assertions and need a live Qdrant and OpenAI [V]. `tests/test_retrieval.py:15` calls `generate_embedding`, which does not exist (the method is `generate_embeddings`), so it raises `AttributeError` [V].

**Run / deploy.** There is no README, Dockerfile, compose file for Qdrant, `.gitignore` or `.env.example` [V]. To run it, someone else would have to infer: start Qdrant, write a `.env`, run `uvicorn app.main:app` from the root, then `streamlit run frontend/app.py` [I].

**Docs vs code.** There is no README to compare against [V].

### Bugs and risks, ranked
1. **Real personal medical data in the repo.** `storage/uploads/sample.pdf` is a genuine lab report. It contains a full name, phone number, bill number, the lab's logo and address, a staff member's name and a signature. `sample_report.docx` contains the same name, a patient ID and author metadata. `logs/app.log` contains health questions [V]. Publication blocker.
2. **Retrieval drops relevant chunks (global top-5 filtered by session afterwards).** As uploads accumulate in one collection, other sessions' chunks fill the top 5 and the current report's chunks are filtered out [V]. Logs: 16 retrievals → **9 returned 0 chunks**, 6 returned 1, 1 returned 2. During that time 13 ingestions went into the same collection [V]. Fix: Qdrant `query_filter` on `session_id` with a payload index.
3. **Path traversal / overwrite on upload.** `os.path.join("storage/uploads", file.filename)` uses the client-supplied name with no sanitisation and no size limit (`app/routes/upload.py:122`) [V].
4. **No safety layer** (disclaimer, emergencies, injection), as described in §4 [V].
5. **Ungrounded follow-ups.** The guard condition lets the LLM answer with zero context once history exists [V].
6. **No access control on sessions, and vectors and uploads never expire** [V].
7. **Health data in logs** [V].
8. **Silent failures.** Errors come back as HTTP 200 [V]. The frontend has no timeouts [V].
9. **Parser gaps**: DOCX tables ignored, no OCR, `.xls` missing `xlrd` [V].
10. **Unpinned and inaccurate `requirements.txt`** [V].
11. **Blocking work in an `async` route.** Embedding runs inside `async def upload_report`, which blocks the event loop [V].
12. **Home-directory git repo.** The repo root is `C:/Users/<user>` (1 commit, 2024-11-30). It shows `.ssh/`, `.claude.json`, `.env`-like files and this project as untracked [V]. One `git add .` there would stage secrets [I].

**Boilerplate signs (neutral):** the uniform banner comments, one-argument-per-line formatting and generic exception/logging scaffolding look consistent with AI-assisted generation [I]. `ParserFactory`, the `RecursiveCharacterTextSplitter` defaults and the MiniLM + Qdrant combination follow common RAG tutorial patterns [I]. The Streamlit CSS is decorative template-style code [I].

---

## 6. Portfolio readiness

### Must fix before publishing
- [ ] **Delete `storage/uploads/sample.pdf`.** It is a real report with PII and third-party lab branding and staff details. Also delete `sample_report.docx`, or replace both with fully synthetic reports and stripped metadata.
- [ ] **Delete `logs/app.log`** and stop logging question text.
- [ ] **Secrets:** `.env` holds a live OpenAI key [V]. Add `.gitignore` (`.env`, `venv/`, `logs/`, `storage/`) and `.env.example`. Rotate the key if it has ever been shared or synced; the folder lives inside OneDrive [V/I].
- [ ] **Create a project-level git repo** inside `Health Bot/`. Do not use the home-directory repo.
- [ ] **Employer/programme material:** the parent folder is `onboard360`, next to other projects and course PDFs [V]. Confirm this was not built for a client, employer or bootcamp with ownership terms [U].
- [ ] **Licences:** add a project licence. Dependencies are permissive except **PyMuPDF (AGPL-3.0)** [I, licence from general knowledge], which matters if the project is ever distributed or hosted as a service. There is no third-party medical content [V].
- [ ] Add a visible "not medical advice" disclaimer and emergency text before any demo.

### What makes reviewers take it seriously
README with an architecture diagram, setup steps and limitations; `docker-compose` (API + Qdrant + UI); a 1–2 minute screen recording using a synthetic report; an **evaluation section with real numbers**; a **safety section**; pytest + GitHub Actions CI.

### Top 5 improvements (ranked)
| # | Improvement | Effort | Why it matters |
|---|---|---|---|
| 1 | Remove PII/secrets, add `.gitignore`/`.env.example`, own repo, synthetic sample reports | 2–3 h | Hard blocker; publishing real health data is the worst possible outcome. |
| 2 | Fix retrieval: Qdrant session filter, use `TOP_K_RESULTS`, fix the context guard, add DOCX table parsing | 3–5 h | The core feature is visibly unreliable (9 of 16 logged retrievals found nothing). |
| 3 | Safety layer: system prompt with delimiters, UI and response disclaimer, emergency/self-harm/pregnancy/child keyword pre-check with a fixed response, refuse diagnosis and dosing | 1 day | The first thing a reviewer of a medical bot checks. Turns "toy" into "thoughtful". |
| 4 | Eval harness: 5–10 synthetic reports and about 50 Q&A pairs (value lookup, out-of-range, missing-info, emergency, injection). Measure retrieval hit rate, exact-value accuracy and refusal correctness. Publish the table | 1.5–2 days | Gives you honest numbers to quote. Rare in portfolio projects. |
| 5 | Engineering hygiene: pytest unit tests with mocked OpenAI/Qdrant, CI, pinned deps, filename sanitisation and size limit, proper error statuses, data TTL/delete endpoint, docker-compose, README | 1.5–2 days | Shows production thinking. Makes it runnable by others in one command. |

### Honest claims
**You can say today:** "Built an end-to-end RAG prototype (FastAPI + Streamlit + Qdrant + local sentence-transformer embeddings + GPT-4.1-mini) that lets a user upload a lab report (PDF/DOCX/Excel) and ask questions about it, with per-session isolation, page-level source citations and short-term chat memory."

**You cannot say:** that it is accurate, evaluated, safe, private or HIPAA/GDPR-aware; that it handles emergencies; that it gives "medical insights" beyond the report's own contents; that it is tested or production-ready; that it uses LangChain or agents; or that it supports multiple LLM providers such as Groq.

---

## 7. Scale indicators

| Indicator | Value |
|---|---|
| Python files (excl. venv) | 27 [V] |
| Total Python lines | 2,001 (616 blank) [V] |
| Lines by area | app 562 · frontend 411 · services 388 · llm 149 · ingestion 148 · retrieval 148 · vectordb 66 · tests 59 · memory 41 · embeddings 29 [V] |
| API endpoints | 3 (`POST /upload`, `POST /chat`, `GET /health`) [V] |
| Prompts | 1 template (`llm/prompt_builder.py`) [V] |
| LLM models | 1 (`gpt-4.1-mini`); 1 embedding model (MiniLM-L6-v2) [V] |
| Documents / chunks indexed | Current Qdrant contents [U]. The log shows 13 ingestions of 2 sample files, about 20 chunks total [V] |
| Sample data files | 2 (1 real report, 1 synthetic-style report with real name) [V] |
| Tests | 3 scripts, 0 assertions, 1 broken [V] |
| Dependencies | 20 lines / 19 unique in `requirements.txt`, 6 unused, 2 missing (`pandas`, `xlrd`), 0 pinned [V] |
| Docs / CI / containers | 0 / 0 / 0 [V] |
| Logged usage | 15 chat questions, 11 uploads (2026-05-26) [V] |

---

## 8. Open questions only you can answer

1. Was this built for `onboard360` (an employer, client, internship or course)? Who owns the code?
2. Is the OpenAI key in `.env` personal, and has the folder been shared or synced anywhere besides OneDrive?
3. Is Qdrant local (Docker?) or a hosted cluster? What does the collection currently hold?
4. Was Groq meant to be a fallback or alternative provider? (The key is read but unused.)
5. Is the intended user a patient, a clinician or both? Should it ever answer general medical questions beyond the report?
6. Which countries or labs' report formats should it support (e.g. Indian lab formats, other languages)?
7. Do you have saved examples of the answers it gave (e.g. to "is it dangerous?") that could seed an eval set?
8. Should it support several reports per session (e.g. trends over time)?
9. Do you want a hosted live demo? That changes the privacy, retention and auth requirements a lot.
10. Was the LangChain dependency set intentional for a planned refactor, or leftover?
11. Is the `RAG - Copy` sibling folder an earlier version of this project?
12. Which Python version do you target? (The venv is 3.14.0, which some ML wheels lag behind.)
