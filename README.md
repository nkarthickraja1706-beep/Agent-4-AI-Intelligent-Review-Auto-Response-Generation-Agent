# ProManage | Agent 4

### AI Intelligent Review Auto-Response Generation Agent

**Technical assessment submission** · Python / Streamlit / OpenAI / SQLite

Generate professional replies to business reviews, check brand-wide response uniqueness, route risky content for review, and enforce approval before publication.

| Submission evidence | Status |
| --- | --- |
| Focused automated suite | 20 tests passed locally on Windows |
| Browser walkthrough | Single generation, 15-review upload, guardrail inspection, rejection and history verified |
| Actual sample output | 15 offline demo rows, clearly labelled; no invented embeddings |
| Live OpenAI attempt | Authentication failed; live response quality remains unverified |
| Real GBP publishing | Disabled by default; not executed |

**Reviewer links:** [Assessment guide](docs/ASSESSMENT.md) · [Architecture](docs/ARCHITECTURE.md) · [Verification evidence](docs/VERIFICATION.md) · [Input workbook](samples/reviews.xlsx) · [Demo output](samples/demo_output.xlsx)

Compact local Streamlit prototype with SQLite persistence, OpenAI structured analysis/drafting/risk classification, actual OpenAI response embeddings, NumPy cosine comparison, and Excel import/export. No separate application server or vector database.

## Technology stack

| Component | Responsibility |
| --- | --- |
| Python and Streamlit | Local application, forms, dashboard and reviewer actions |
| OpenAI SDK | Structured analysis, generation, risk classification and live embeddings |
| Pydantic | Input constraints and structured model-output validation |
| NumPy | Cosine similarity against stored response vectors |
| SQLite | Current reviews, response versions, embeddings and brand settings |
| Pandas and OpenPyXL | Tabular views and safe Excel import/export |
| python-dotenv | Environment-based configuration |
| pytest and Streamlit AppTest | Offline service and UI verification |

## Clone the submission

```powershell
git clone https://github.com/nkarthickraja1706-beep/Agent-4-AI-Intelligent-Review-Auto-Response-Generation-Agent.git
cd Agent-4-AI-Intelligent-Review-Auto-Response-Generation-Agent
```

## Windows setup

Use Python 3.11 or newer. From this directory in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Set `OPENAI_API_KEY` in `.env` to use live mode. Models and database path are configurable there. Default models are `gpt-4.1-mini` and `text-embedding-3-small`; availability depends on your account. Demo mode is the default and needs no credentials. Live mode transmits review data and relevant prior replies to OpenAI; use data you are authorized to process.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\sample_output.py
```

## Workflow

1. Set brand tone, guidelines, optional style templates, location context, preferred language and threshold in Brand settings. Auto follows the review language. Live generation supports English, Tamil, Hindi and multilingual text.
2. Enter one review or upload [the 15-review workbook](samples/reviews.xlsx). All nine requested columns are required. IDs should be Excel text cells to preserve leading zeros. Each valid row commits independently; validation errors are shown with row numbers. Repeated location/review IDs are skipped with an error rather than overwritten.
3. Inspect sentiment, response, warnings and uniqueness in the approval queue. Edit/revalidate or regenerate. Every change resets approval to Pending and retains previous generated versions. Rejection persists. Approval is available only after safety and uniqueness pass.
4. Approve, refresh the dashboard, then use **Simulate publish** for local-only publication. This never calls Google. Unapproved, unsafe, demo and unverified responses cannot publish. Published records are locked.
5. Filter by brand/store and download the exact requested output columns. Missing semantic scores remain blank, not invented.

## Configuration

| Variable | Default / requirement |
| --- | --- |
| `OPENAI_API_KEY` | Required only for live generation; never commit it |
| `OPENAI_MODEL` | `gpt-4.1-mini` |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` |
| `DATABASE_PATH` | `promanage.db`, created automatically |
| `SIMILARITY_THRESHOLD` | `0.85`; persisted per-brand settings take precedence |
| `ENABLE_REAL_PUBLISHING` | `false` |
| `GBP_ACCESS_TOKEN` | Authorized OAuth token, required for real GBP publishing |
| `GBP_ACCOUNT_ID` | Raw account ID, required for real GBP publishing |

The application loads `.env` without overriding existing process environment variables. If authentication fails after editing `.env`, check whether an older key is already configured in the shell environment. Never paste credentials into reviews, templates, screenshots or issue reports.

## Uniqueness and safety

Live mode analyzes context before generation, validates structured outputs with Pydantic, embeds the response using the OpenAI Embeddings API, and compares it against **every saved version from the same store OR same brand**, including earlier rows in the current batch. Store and brand keys are case-insensitive. Versions include rejected and replaced replies to discourage reuse.

Exact comparison applies Unicode normalization, whitespace normalization and case folding. Semantic comparison uses cosine similarity, clipped to [0, 1]. Score = `100 × (1 − maximum non-negative cosine similarity)`; empty live history scores 100. The default similarity threshold is 0.85. An initial draft gets at most three retries. Similar historical replies are placed in retry context (up to 30); comparisons still cover all history. Unresolved similarity blocks approval. Zero/invalid vectors fail validation. Model changes trigger re-embedding of history; dimension mismatches or migration failures block validation, never silently compare incompatible spaces.

SQLite serializes generation/check/save transactions so concurrent sessions cannot bypass batch history. This favors correctness over throughput; API calls hold a write lock and other writers may time out after 60 seconds.

Deterministic checks plus an independent structured AI classifier flag legal, medical, financial and sensitive complaints, injection, contact/private information and unauthorized commitments. All model inputs are explicitly untrusted data. Prompts prohibit invented facts, confidential disclosure, refunds and promises. No keyword list or model guarantees complete safety; conservative risk flags cannot be manually bypassed in this prototype. Risky complaints may be edited/rejected but require an external human escalation process before publication. API failures are sanitized and block approval. Excel imports reject formulas and oversized archives; exported formula-like strings are escaped.

## Demo and actual sample output

[demo_output.xlsx](samples/demo_output.xlsx) is produced by actually running the offline demo on all 15 sample reviews. It is **not live AI output**. Demo replies are deterministic fixtures for UI and pipeline demonstration, with simple multilingual heuristics. No artificial vectors or fabricated semantic scores are used. Exact duplicates can report zero; other demo scores are blank. Demo risk/uniqueness warnings block approval and publishing. Revalidate in live mode to complete that workflow. The five short positive fixtures have distinct context-sensitive replies; this is not evidence of live semantic diversity.

Tests use explicitly labelled vector/API doubles to verify comparison, retries, model migration, persistence, approval and local publishing without cost. Streamlit AppTest exercises the dashboard and generation. Live model quality and semantic nonrepetition require running with real credentials.

## Optional authorized GBP adapter

Real publishing is disabled by default. To enable it, set `ENABLE_REAL_PUBLISHING=true`, a valid authorized `GBP_ACCESS_TOKEN` with the Google Business Profile management scope, and `GBP_ACCOUNT_ID`. Use real raw location/review IDs and an account with Google API access. The UI additionally requires explicit authorization for the selected approved reply. The adapter uses Google's v4 review-reply PUT endpoint and confirms the returned comment before recording success. OAuth acquisition/refresh is outside this prototype.

An intent record is persisted before a remote call. Timeouts, failures or ambiguous responses leave the item locked as **Publishing — reconciliation required**; verify the state in GBP before administrator reconciliation. No automatic retry claims publication success. This local prototype has no authentication, role separation, encryption at rest or production audit/retention policy; keep it on a trusted machine and do not expose it publicly.

## Files and API references

- [app.py](app.py): dashboard and input/approval workflows.
- [promanage/](promanage/): models, AI, uniqueness, guardrails, database, orchestration, publishing and Excel modules.
- [tests/](tests/): focused offline tests and Streamlit smoke test.
- [scripts/sample_output.py](scripts/sample_output.py): reproducible sample workbook and demo output generator.
- Official OpenAI documentation: [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [embeddings](https://developers.openai.com/api/docs/guides/embeddings).

Actual live API verification returned AuthenticationError before generation. samples/live_output.xlsx records that blocked outcome. No live AI replies or semantic quality results are claimed. With a valid key, run python scripts/live_sample.py to generate live output for all 15 reviews (API usage applies; no publication).
