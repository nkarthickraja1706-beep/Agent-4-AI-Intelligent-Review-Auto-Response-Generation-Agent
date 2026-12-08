from .models import Review, Settings
from .database import now
from .guardrails import review_flags, response_flags
from .uniqueness import compare
from .publishing import publish_gbp

class Service:
    def __init__(self, db, ai):
        self.db, self.ai = db, ai

    def generate(self, review, settings, edited=None, replace=False):
        review = Review.model_validate(review)
        settings = Settings.model_validate(settings)
        with self.db.transaction() as con:
            existing = con.execute('SELECT data FROM responses WHERE location=? AND review_id=?', (review.location_id.casefold(), review.review_id)).fetchone()
            if existing and not replace:
                raise ValueError('Review already exists; use regeneration or editing in the approval queue')
            if existing:
                previous = self.db.get(con, review.location_id, review.review_id)
                if previous['publishing'] != 'Not published':
                    raise ValueError('Published or uncertain publication records are locked')
            data = {'review': review.model_dump(mode='json'), 'response': '', 'sentiment': '',
                    'language': '', 'score': None, 'warnings': [], 'guardrail': 'Blocked',
                    'approval': 'Pending', 'publishing': 'Not published', 'published_date': '',
                    'error': '', 'demo': self.ai.demo, 'revision': now(), 'settings': settings.model_dump()}
            try:
                analysis = self.ai.analyze(review)
                data.update(sentiment=analysis.sentiment, language=analysis.language if settings.language == 'Auto' else settings.language)
                history = self.db.history(con, review)
                # Migrate incompatible vectors in live mode, never compare unrelated spaces.
                if not self.ai.demo:
                    for h in history:
                        if h['embedding_model'] != self.ai.embedding_model or h['embedding'] is None:
                            h['embedding'] = self.ai.embed(h['response'])
                            h['embedding_model'] = self.ai.embedding_model
                            import json
                            con.execute('UPDATE history SET embedding=?,embedding_model=? WHERE id=?',
                                (json.dumps(h['embedding']), h['embedding_model'], h['id']))
                attempts = 1 if edited is not None else 4
                for attempt in range(attempts):
                    response = edited if edited is not None else self.ai.generate(review, settings, analysis, [h['response'] for h in history[:30]], attempt)
                    if not response.strip() or len(response) > 4000:
                        raise ValueError('Response must contain 1–4000 characters')
                    embedding = self.ai.embed(response)
                    unique = compare(response, embedding, self.ai.embedding_model, history, settings.threshold)
                    if not unique['similar']:
                        break
                    # Include the closest matching responses in retry context.
                    history.sort(key=lambda h: compare(response, embedding, self.ai.embedding_model, [h], settings.threshold)['max_similarity'], reverse=True)
                risk = self.ai.assess(review, response)
                warnings = sorted(set(review_flags(review.text) + analysis.risks + response_flags(response) + risk.reasons))
                if not risk.safe and not risk.reasons:
                    warnings.append('AI risk classifier rejected response')
                if unique['similar']:
                    warnings.append('Unresolved similarity: manual review required')
                if not unique['verified']:
                    warnings.append('Semantic uniqueness unverified' if not unique['incompatible'] else 'Incompatible or unavailable historical embeddings')
                if self.ai.demo:
                    warnings.append('DEMO: no AI safety classification or semantic embeddings')
                data.update(response=response, score=unique['score'], uniqueness=unique, warnings=warnings,
                            guardrail='Clear' if not warnings else 'Manual review', attempts=attempt + 1)
                self.db.save(con, data, embedding, self.ai.embedding_model, archive=True)
            except Exception as exc:
                # Keep credentials, prompts, and provider payloads out of public UI/Excel.
                data.update(error=f'{type(exc).__name__}: generation/validation failed; check configuration and retry.', warnings=['Generation or validation incomplete'])
                self.db.save(con, data)
            return data

    def decide(self, location, review_id, status, revision):
        if status not in ('Approved', 'Rejected', 'Pending'):
            raise ValueError('Invalid approval status')
        with self.db.transaction() as con:
            data = self.db.get(con, location, review_id)
            if data['revision'] != revision:
                raise ValueError('Response changed; reload before deciding')
            if data['publishing'] != 'Not published':
                raise ValueError('Publication record is locked')
            if status == 'Approved' and (data['guardrail'] != 'Clear' or not data['response'] or data['error']):
                raise ValueError('Resolve safety and uniqueness checks before approval')
            data.update(approval=status, revision=now())
            self.db.save(con, data)

    def publish(self, location, review_id, revision, real=False):
        with self.db.transaction() as con:
            data = self.db.get(con, location, review_id)
            if data['revision'] != revision or data['approval'] != 'Approved' or data['guardrail'] != 'Clear' or data['error'] or data['demo']:
                raise ValueError('Current approved, fully validated live response required')
            if data['publishing'] != 'Not published':
                raise ValueError('Already published or awaiting reconciliation')
            if real:
                # Persist intent first: an ambiguous timeout must never enable blind retry.
                data['publishing'] = 'Publishing — reconciliation required'
                self.db.save(con, data)
            else:
                data.update(publishing='Simulated published (LOCAL ONLY)', published_date=now(), revision=now())
                self.db.save(con, data)
        if real:
            try:
                publish_gbp(data['review'], data['response'])
            except Exception as exc:
                with self.db.transaction() as con:
                    data['error'] = f'{type(exc).__name__}: GBP confirmation unavailable; reconcile remotely.'
                    self.db.save(con, data)
                raise ValueError(data['error']) from None
            with self.db.transaction() as con:
                data.update(publishing='Published to GBP', published_date=now(), revision=now())
                self.db.save(con, data)
        return data
