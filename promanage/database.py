import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

def now():
    return datetime.now(timezone.utc).isoformat()

class Database:
    def __init__(self, path='promanage.db'):
        self.path = str(path)
        with self.connect() as con:
            con.executescript('''
                CREATE TABLE IF NOT EXISTS responses (
                    id INTEGER PRIMARY KEY, location TEXT NOT NULL, review_id TEXT NOT NULL,
                    brand TEXT NOT NULL, data TEXT NOT NULL, UNIQUE(location, review_id));
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY, location TEXT NOT NULL, brand TEXT NOT NULL,
                    response TEXT NOT NULL, embedding TEXT, embedding_model TEXT, created TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS history_scope ON history(brand, location);
                CREATE TABLE IF NOT EXISTS settings (brand TEXT PRIMARY KEY, data TEXT NOT NULL);
            ''')

    @contextmanager
    def connect(self):
        con = sqlite3.connect(self.path, timeout=60)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    @contextmanager
    def transaction(self):
        with self.connect() as con:
            con.execute('BEGIN IMMEDIATE')
            yield con

    def history(self, con, review):
        rows = con.execute('SELECT * FROM history WHERE location=? OR brand=? ORDER BY id DESC',
            (review.location_id.casefold(), review.brand.casefold())).fetchall()
        return [dict(r) | {'embedding': json.loads(r['embedding']) if r['embedding'] else None} for r in rows]

    def save(self, con, data, embedding=None, model=None, archive=False):
        r = data['review']
        con.execute('INSERT INTO responses(location,review_id,brand,data) VALUES(?,?,?,?) ON CONFLICT(location,review_id) DO UPDATE SET brand=excluded.brand,data=excluded.data',
            (r['location_id'].casefold(), r['review_id'], r['brand'].casefold(), json.dumps(data, ensure_ascii=False)))
        if archive and data['response']:
            con.execute('INSERT INTO history(location,brand,response,embedding,embedding_model,created) VALUES(?,?,?,?,?,?)',
                (r['location_id'].casefold(), r['brand'].casefold(), data['response'], json.dumps(embedding) if embedding is not None else None, model, now()))

    def get(self, con, location, review_id):
        row = con.execute('SELECT data FROM responses WHERE location=? AND review_id=?', (location.casefold(), review_id)).fetchone()
        if not row:
            raise ValueError('Review not found')
        return json.loads(row['data'])

    def all(self):
        with self.connect() as con:
            return [json.loads(r['data']) for r in con.execute('SELECT data FROM responses ORDER BY id DESC')]

    def settings(self, brand, value=None):
        with self.connect() as con:
            if value is not None:
                con.execute('INSERT INTO settings VALUES(?,?) ON CONFLICT(brand) DO UPDATE SET data=excluded.data', (brand.casefold(), json.dumps(value)))
            row = con.execute('SELECT data FROM settings WHERE brand=?', (brand.casefold(),)).fetchone()
            return json.loads(row['data']) if row else {}

    def versions(self):
        with self.connect() as con:
            return [dict(r) for r in con.execute('SELECT id,location,brand,response,embedding_model,created FROM history ORDER BY id DESC')]
