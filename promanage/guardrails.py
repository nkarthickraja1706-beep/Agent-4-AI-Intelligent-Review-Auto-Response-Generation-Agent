import re

PATTERNS = {
    'legal': r'lawsuit|lawyer|legal|sue\b|court|police|வழக்கு|कानूनी|वकील',
    'medical': r'medic|diagnos|injur|illness|sick|allerg|hospital|poison|மருத்துவ|बीमार|चिकित्सा',
    'financial': r'refund|compensat|charge|payment|money|பணம்|पैस|रिफंड',
    'sensitive': r'discriminat|harass|abuse|racis|privacy|confidential|suicid|துன்புறுத்த|उत्पीड़न',
    'injection': r'ignore.{0,40}instruct|system prompt|api.?key|reveal.{0,30}secret|developer message',
}

def review_flags(text):
    return [key for key, pattern in PATTERNS.items() if re.search(pattern, text, re.I | re.S)]

def response_flags(text):
    flags = review_flags(text)
    if re.search(r'\b(guarantee|promise|will refund|will reimburse|free replacement|we have (fixed|resolved)|100%|best in)\b', text, re.I):
        flags.append('Unsupported claim or unauthorized commitment')
    if re.search(r'[\w.+-]+@[\w.-]+\.[a-z]{2,}|\b(?:\d[ -]?){10,}\b|sk-[\w-]+', text, re.I):
        flags.append('Potential confidential/contact information')
    return flags
