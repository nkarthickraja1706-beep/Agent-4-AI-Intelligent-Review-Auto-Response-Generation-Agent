import re
import unicodedata
import numpy as np

def normalized(text):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', text)).strip().casefold()

def vector(value):
    a = np.asarray(value, dtype=float)
    if a.ndim != 1 or not a.size or not np.isfinite(a).all() or np.linalg.norm(a) == 0:
        raise ValueError('Invalid embedding vector')
    return a

def compare(text, embedding, model, history, threshold=0.85):
    maximum, incompatible, exact = 0.0, False, False
    a = vector(embedding) if embedding is not None else None
    for old in history:
        if normalized(text) == normalized(old['response']):
            exact, maximum = True, 1.0
        b = old.get('embedding')
        if a is None or b is None or old.get('embedding_model') != model:
            incompatible = True
            continue
        b = vector(b)
        if a.shape != b.shape:
            incompatible = True
            continue
        maximum = max(maximum, float(np.clip(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)), 0, 1)))
    verified = a is not None and not incompatible
    return {'score': round(100 * (1 - maximum), 2) if verified or exact else None,
            'max_similarity': maximum, 'similar': exact or (bool(history) and maximum >= threshold),
            'verified': verified, 'incompatible': incompatible, 'exact': exact}
