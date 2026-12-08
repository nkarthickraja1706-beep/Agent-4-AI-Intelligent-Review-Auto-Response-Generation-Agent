# Assessment reviewer guide

## Scope

This submission implements Agent 4: AI Intelligent Review Auto-Response Generation Agent. It is a compact local prototype intended to demonstrate generation, semantic uniqueness, guardrails, approval, publishing gates and Excel operations. It does not claim production readiness or successful live AI quality validation.

## Five-minute walkthrough

1. Follow the [Windows setup](../README.md#windows-setup) and open the Streamlit URL.
2. Keep **Demo mode (offline)** enabled. No API key is required.
3. In **Brand settings**, configure the brand name, tone, guidelines, optional templates, location and preferred language. Demo fixtures do not fully implement tone/template customization; live prompts receive these settings.
4. In **Generate review**, use a unique Review ID, the default store/brand, and `Good Staff`. The offline reply acknowledges the staff without inventing service details.
5. In **Bulk Excel**, upload [reviews.xlsx](../samples/reviews.xlsx) and select **Process workbook**. There are 15 diverse examples, including the five required short reviews, complaints, mixed feedback, Tamil, Hindi, multilingual text and injection.
6. In **Approval queue**, select **Refresh dashboard**. Inspect R006 (refund), R007 (legal), R008 (medical), R009 (mixed), R014 (injection) and R015 (duplicate).
7. Edit a reply and select **Save & revalidate**, or select **Regenerate**. The saved version returns to Pending. **Reject** persists the rejection. Refresh to view changed status.
8. In **Response history**, filter by brand/store and download Excel. Open the response-version expander to see retained history.

Approval and publishing remain disabled for demo output because semantic validation has not occurred. This is an intentional safety gate, not a claim that offline fixtures have passed live validation.

## Live evaluation

Configure a valid OpenAI key and disable demo mode. Create a new review or regenerate a saved one. Inspect the actual generated reply, semantic score and guardrails. Only a Clear result may be Approved; refresh and use **Simulate publish** to record a local-only publication. Real publishing requires separate GBP configuration and explicit UI authorization.

The sample runner `python scripts/live_sample.py` writes actual live outcomes to [live_output.xlsx](../samples/live_output.xlsx) and persists its local history in an ignored SQLite database. It stops at the first API/validation error. The committed workbook currently records the authentication failure encountered during implementation, not successful AI output.

## Requirements traceability

| Requirement | Implementation | Evidence / qualification |
| --- | --- | --- |
| Single and bulk input | [app.py](../app.py), [excel.py](../promanage/excel.py) | Browser walkthrough and UI test |
| Nine input columns and validation | [models.py](../promanage/models.py) | Pydantic constraints; sample workbook |
| Brand configuration | Brand settings table and form | Persistent tone, guidelines, templates, location, language, threshold |
| Context and sentiment before generation | [ai.py](../promanage/ai.py), [service.py](../promanage/service.py) | Separate structured analysis call |
| Positive, negative, neutral, mixed | Analysis schema and dashboard | Sample cases; mixed-review test |
| English, Tamil, Hindi, multilingual | Language instructions and validated preferred-language setting | Offline language cases tested; live quality unverified |
| Structured outputs | OpenAI `responses.parse` and Pydantic | SDK contract test uses a test double |
| Actual semantic embeddings | OpenAI embeddings endpoint | Implemented live path; no successful live call claimed |
| SQLite persistence | [database.py](../promanage/database.py) | Persistent approvals and version history tests |
| Store and brand comparisons, including batch | SQL scope: same location OR same brand | Cross-store, same-store and unrelated-brand tests |
| Exact and cosine similarity | [uniqueness.py](../promanage/uniqueness.py) | Normalization, cosine, zero vector and model-mismatch tests |
| Threshold, score and retries | Settings and generation loop | Default 0.85; initial attempt plus three retries |
| Empty/incompatible history | Empty-history score; historical re-embedding | Tests cover empty history and model migration |
| Legal, medical, financial, sensitive risks | Deterministic patterns plus structured classifier | Parameterized risk tests |
| Injection and unauthorized commitments | System instructions, response checks, independent AI assessment | Injection and unsafe-edit tests |
| Approval, editing, regeneration, rejection | Transactional service actions | Approval reset, stale revision and rejection persistence tests |
| Publication gates | [publishing.py](../promanage/publishing.py), service | Unapproved/repeated publish tests; real adapter disabled test |
| Local simulation and optional GBP | Explicitly distinct publishing statuses | Simulation exercised with a test double; no real publication |
| Dashboard and export | Five Streamlit tabs | Browser walkthrough; exact requested output columns |
| Error and Excel safety | Sanitized API errors, workbook limits, formula rejection/escaping | API failure and Excel tests |

## Input contract

| Column | Validation |
| --- | --- |
| Review ID | Required text; unique together with GBP Location ID |
| GBP Location ID | Required text; raw ID for real publishing |
| Business Name | Required text |
| Brand Name | Required text; case-insensitive history/settings key |
| Business Category | Required text |
| Review Text | 1–10,000 characters |
| Star Rating | Integer from 1 to 5 |
| Reviewer Name | Required column; value may be empty |
| Review Date | Valid date; ISO `YYYY-MM-DD` recommended |

Maximum workbook size is 10 MB, expanded ZIP content 50 MB, 1000 review rows and 30 columns. Formulas and duplicate columns are rejected. Invalid rows are reported and skipped. IDs should be stored as text to preserve leading zeros.

## Output contract

The exported columns are: Review ID, Business Name, Review Sentiment, Generated Response, Response Uniqueness Score, Language, Guardrail Status, Approval Status, Publishing Status, Published Date, Error Details.

An empty score means unavailable validation, not zero similarity. Zero denotes maximum similarity, including exact duplicates. Published Date is a UTC timestamp only when publication or local simulation succeeds.

## Submission boundaries

- AI safety classification is probabilistic; deterministic checks are intentionally conservative.
- Flagged complaints cannot be approved through a manual override. They require an external escalation process.
- Demo responses are deterministic examples; live generation is LLM-based, not random-template based.
- SQLite write transactions include API calls, limiting concurrent throughput.
- Authentication, reviewer roles, credential refresh, production audit logs and data-retention controls are outside scope.
- Remote publication failures require administrator reconciliation; no automatic retry is offered for uncertain outcomes.
- Dependencies are version-ranged. The local evidence is from the installed Windows environment; CI results must be evaluated independently.
