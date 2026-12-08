# Architecture and design decisions

## Processing flow

```mermaid
flowchart TD
    A[Single review or Excel workbook] --> B[Pydantic input validation]
    B --> C[Load brand settings]
    C --> D[Structured sentiment and context analysis]
    D --> E[Generate personalized response]
    E --> F[OpenAI response embedding]
    F --> G[Exact and cosine comparison against store or brand history]
    G -->|Similar: up to three retries| E
    G --> H[Deterministic and structured AI safety checks]
    H --> I[Persist Pending response and version in SQLite]
    I --> J{Clear checks?}
    J -->|No| K[Edit, regenerate, reject or external escalation]
    K -->|Edit or regenerate| D
    J -->|Yes| L[Human approval]
    L --> M[Local simulated publication]
    L --> N[Optional authorized GBP adapter]
```

Demo mode substitutes deterministic offline analysis/drafting and supplies no embeddings. It therefore stops at manual review and cannot follow the successful publishing path.

## Module responsibilities

| Module | Responsibility |
| --- | --- |
| `app.py` | UI, session interactions, bulk orchestration and downloads |
| `models.py` | Review, settings, analysis, draft and risk schemas |
| `ai.py` | Live OpenAI adapter and explicit offline demonstration adapter |
| `uniqueness.py` | Text normalization, vector validation and cosine scoring |
| `guardrails.py` | Deterministic complaint, injection and response checks |
| `database.py` | SQLite schema, transactions and persistence |
| `service.py` | Generation/revalidation, retries, approvals and publication gates |
| `excel.py` | Workbook validation, row conversion and formula-safe exports |
| `publishing.py` | Optional Google Business Profile reply adapter |

## Storage model

`responses` stores the current record keyed by normalized location and review ID. Its JSON payload contains review input, generated response, sentiment, language, warnings, uniqueness, settings snapshot, approval, publication and revision information.

`history` stores generated response versions with store, brand, embedding model, embedding JSON and creation timestamp. Rejected/replaced versions remain eligible for similarity checks. Earlier batch rows are available immediately to subsequent rows. Discarded retry candidates are not archived.

`settings` stores per-brand configuration. A generation call snapshots the settings into the response record. Changing settings does not retroactively revalidate old approvals; regenerate or edit to apply new settings.

## Semantic uniqueness

1. Fetch all response versions matching the current store OR brand.
2. In live mode, re-embed historical text if its embedding is unavailable or from another model.
3. Embed the candidate response with the current model.
4. Detect exact duplicates after Unicode/whitespace/case normalization.
5. Compute cosine similarity over compatible vectors. Clamp each score to [0, 1].
6. Set uniqueness to `100 * (1 - maximum_similarity)`. Empty valid live history gives 100.
7. Retry on similarity at or above the threshold, including closest historical replies in context. Limit context to 30 examples, but compare all stored versions.
8. After three retries, persist unresolved similarity as a manual-review warning.

With threshold 0.85, a reply can pass similarity checks with a uniqueness score above 15. This score is a distance-derived metric, not a probability of originality. Exact duplicates always fail, independent of model compatibility.

## Approval and publishing

New and edited responses start Pending. Only Clear, nonempty, error-free responses may be Approved. Rejection is persistent. A revision timestamp prevents acting on stale approval/publication state. Published or uncertain-publication records are locked against editing.

Local simulation records `Simulated published (LOCAL ONLY)` without contacting Google. Real publishing additionally requires configuration, OAuth credentials and UI confirmation. The service stores publication intent before the remote call, then marks success only when the adapter confirms the returned comment. Errors leave reconciliation required, preventing blind retries.

## Tradeoffs

SQLite and JSON payloads keep the assessment compact and portable. `BEGIN IMMEDIATE` serializes comparison plus save and prevents concurrent writers from checking the same stale history, at the expense of holding a write lock during API calls. The app is suitable for a trusted local assessment, not public multi-tenant deployment.

Prompt separation and JSON serialization mark review text, metadata, settings and history as untrusted data. This reduces instruction confusion but is not a formal prompt-injection guarantee. Deterministic and AI safety layers deliberately fail closed when validation is incomplete.
