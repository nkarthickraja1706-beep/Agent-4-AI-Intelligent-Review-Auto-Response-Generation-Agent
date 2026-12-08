# Verification record

Date: 2026-12-08. Platform: Windows, Python 3.14.7.

## Automated execution

Command: `.\.venv\Scripts\python.exe -m pytest -q`

The completed suite reported **20 passed**. Tests are offline and do not depend on OpenAI or GBP credentials. Vector/API doubles are explicitly test-only, not production semantic embeddings.

Coverage includes cosine scoring, exact duplicates, empty history, incompatible models, history migration, same-brand cross-store comparisons, retry exhaustion, unrelated brands, complaint risk categories, contextual short replies, multilingual fixtures, approval and edit gates, local publication, stale revisions, persistent rejection, API failures, Excel formula handling and Streamlit generation.

The GitHub Actions workflow reruns the suite and sample generation on Python 3.12/Linux. Its remote result is not implied by the local result; inspect the repository Actions tab after pushing.

## Actual browser walkthrough

- Opened the running Streamlit application at `http://127.0.0.1:8501`.
- Generated a `Good Staff` review and verified the staff-specific offline reply.
- Uploaded all 15 sample workbook rows successfully.
- Verified dashboard totals after those actions: 9 Positive, 4 Negative, 1 Neutral and 2 Mixed, including the extra single-review example.
- Inspected the refund complaint, its financial warning, and disabled Approve/Simulate publish controls.
- Rejected that demo reply and verified the persisted Rejected status.
- Opened response history and verified Excel download availability.
- Confirmed 16 locally saved reviews and zero published records.
- Checked the Streamlit health endpoint: `ok`.

These walkthrough records remain only in the ignored local database. A fresh clone starts with an empty database.

## Workbook evidence

| Artifact | Actual contents |
| --- | --- |
| [reviews.xlsx](../samples/reviews.xlsx) | 15 synthetic input reviews |
| [demo_output.xlsx](../samples/demo_output.xlsx) | 15 actual offline pipeline results; no semantic embeddings |
| [live_output.xlsx](../samples/live_output.xlsx) | One blocked live attempt with AuthenticationError |

The offline generator ran successfully and asserted no generation errors. Scores are unavailable except exact-duplicate outcomes. All sample outputs are synthetic assessment data, not customer records.

## Live verification limitations

An OpenAI credential was present, but the actual live call returned AuthenticationError before producing a reply. No successful live generation, live semantic comparison or model-quality evaluation is claimed. Real GBP publication was not attempted. Unit tests validate the SDK call shape and local orchestration, not provider availability or live response quality.

To complete external validation, configure valid credentials, run `python scripts/live_sample.py`, inspect all actual replies and similarity scores, and perform local simulated publication only after approval. Real GBP evaluation requires an authorized account and deliberate publication of an approved response.
