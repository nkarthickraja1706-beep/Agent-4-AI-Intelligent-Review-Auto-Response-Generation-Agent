"""Run real API validation on sample reviews; persist only actual outcomes."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv
from promanage.ai import LiveAI
from promanage.database import Database
from promanage.models import Settings
from promanage.service import Service
from promanage.excel import read_reviews, workbook, export_rows, OUTPUT_COLUMNS

load_dotenv()
reviews, errors = read_reviews(Path('samples/reviews.xlsx').read_bytes())
assert not errors
service = Service(Database('samples/live_sample.db'), LiveAI())
results = []
for review in reviews:
    result = service.generate(review, Settings(), replace=True)
    results.append(result)
    Path('samples/live_output.xlsx').write_bytes(workbook(export_rows(results), OUTPUT_COLUMNS))
    print(f"{review.review_id}: {result['guardrail']}; score={result['score']}; attempts={result.get('attempts', 0)}; {result['error']}", flush=True)
    if result['error']:
        print('Stopped after API/validation failure; workbook contains actual failure, no fabricated reply.', flush=True)
        break
print(f'Actual live outcomes exported: {len(results)}; no publication attempted.', flush=True)
