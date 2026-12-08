from io import BytesIO
import zipfile
import pandas as pd
from openpyxl import load_workbook
from .models import Review

INPUT_COLUMNS = [f.alias for f in Review.model_fields.values()]
OUTPUT_COLUMNS = ['Review ID', 'Business Name', 'Review Sentiment', 'Generated Response', 'Response Uniqueness Score', 'Language', 'Guardrail Status', 'Approval Status', 'Publishing Status', 'Published Date', 'Error Details']

def read_reviews(content):
    if len(content) > 10 * 1024 * 1024:
        raise ValueError('Workbook exceeds 10 MB')
    with zipfile.ZipFile(BytesIO(content)) as z:
        if sum(i.file_size for i in z.infolist()) > 50 * 1024 * 1024:
            raise ValueError('Expanded workbook exceeds 50 MB')
    wb = load_workbook(BytesIO(content), data_only=False, read_only=True)
    try:
        sheet = wb.active
        if sheet.max_row > 1001 or sheet.max_column > 30:
            raise ValueError('Maximum 1000 reviews and 30 columns')
        rows = list(sheet.values)
        if not rows or any(c not in rows[0] for c in INPUT_COLUMNS):
            raise ValueError('Missing required input columns')
        if len(set(rows[0])) != len(rows[0]):
            raise ValueError('Duplicate column names')
        reviews, errors, seen = [], [], set()
        for number, row in enumerate(rows[1:], 2):
            if not any(v is not None for v in row):
                continue
            try:
                raw = dict(zip(rows[0], row))
                if any(isinstance(v, str) and v.startswith('=') for v in row):
                    raise ValueError('Formula cells are not accepted')
                for key in INPUT_COLUMNS:
                    if key not in ('Star Rating', 'Review Date'):
                        raw[key] = str(raw[key]) if raw[key] is not None else ''
                review = Review.model_validate(raw)
                key = (review.location_id.casefold(), review.review_id)
                if key in seen:
                    raise ValueError('Duplicate review ID for this location in workbook')
                seen.add(key)
                reviews.append(review)
            except Exception as exc:
                errors.append({'row': number, 'error': str(exc)[:500]})
        return reviews, errors
    finally:
        wb.close()

def export_rows(records):
    return [dict(zip(OUTPUT_COLUMNS, [d['review']['review_id'], d['review']['business'], d['sentiment'], d['response'], d['score'], d['language'], d['guardrail'] + ': ' + '; '.join(d['warnings']), d['approval'], d['publishing'], d['published_date'], d['error']])) for d in records]

def workbook(rows, columns=None):
    def safe(value):
        if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
            return "'" + value
        return value
    frame = pd.DataFrame(rows, columns=columns).map(safe)
    stream = BytesIO()
    with pd.ExcelWriter(stream, engine='openpyxl') as writer:
        frame.to_excel(writer, index=False, sheet_name='Reviews')
        writer.sheets['Reviews'].freeze_panes = 'A2'
    return stream.getvalue()
