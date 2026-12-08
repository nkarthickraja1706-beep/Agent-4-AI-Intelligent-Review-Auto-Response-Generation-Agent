import json
import os
import re
import urllib.request

def publish_gbp(review, response):
    if os.getenv('ENABLE_REAL_PUBLISHING', 'false').lower() != 'true':
        raise ValueError('Real publishing is disabled')
    token, account = os.getenv('GBP_ACCESS_TOKEN'), os.getenv('GBP_ACCOUNT_ID')
    if not token or not account:
        raise ValueError('Authorized GBP OAuth access token and account ID required')
    parts = [account, review['location_id'], review['review_id']]
    if not all(re.fullmatch(r'[A-Za-z0-9_-]+', x) for x in parts):
        raise ValueError('GBP IDs must be raw IDs, not resource paths')
    url = f'https://mybusiness.googleapis.com/v4/accounts/{account}/locations/{parts[1]}/reviews/{parts[2]}/reply'
    request = urllib.request.Request(url, data=json.dumps({'comment': response}).encode(), method='PUT',
        headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=30) as result:
        body = json.load(result)
    if body.get('comment') != response:
        raise ValueError('GBP did not confirm the submitted reply; reconcile remotely before retrying')
    return body
