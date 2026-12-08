import os
from datetime import date
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from promanage.ai import DemoAI, LiveAI
from promanage.database import Database
from promanage.models import Review, Settings
from promanage.service import Service
from promanage.excel import read_reviews, export_rows, workbook, OUTPUT_COLUMNS

load_dotenv()
st.set_page_config(page_title='ProManage · Agent 4', layout='wide')
st.title('ProManage · Intelligent Review Responses')
demo = st.sidebar.toggle('Demo mode (offline)', value=True)
if demo:
    st.warning('DEMO — deterministic offline examples, no OpenAI calls or semantic embeddings. Approval and publishing remain blocked until live validation.')
elif not os.getenv('OPENAI_API_KEY'):
    st.error('Set OPENAI_API_KEY in .env before using live mode.')
    st.stop()
db = Database(os.getenv('DATABASE_PATH', 'promanage.db'))
service = Service(db, DemoAI() if demo else LiveAI())

def settings_for(brand):
    return Settings.model_validate(db.settings(brand) or {'threshold': float(os.getenv('SIMILARITY_THRESHOLD', '0.85'))})

def action(fn):
    try:
        result = fn()
        if isinstance(result, dict) and result.get('error'):
            st.error(result['error'])
        else:
            st.success('Saved successfully.')
        return result
    except Exception as exc:
        st.error(str(exc) if isinstance(exc, ValueError) else f'{type(exc).__name__}: operation failed')

records = db.all()
brands = sorted({r['review']['brand'] for r in records})
brand_filter = st.sidebar.selectbox('Brand filter', ['All'] + brands)
stores = sorted({r['review']['location_id'] for r in records if brand_filter == 'All' or r['review']['brand'] == brand_filter})
store_filter = st.sidebar.selectbox('Store filter', ['All'] + stores)
filtered = [r for r in records if (brand_filter == 'All' or r['review']['brand'] == brand_filter) and (store_filter == 'All' or r['review']['location_id'] == store_filter)]
cols = st.columns(4)
for col, sentiment in zip(cols, ['Positive', 'Negative', 'Neutral', 'Mixed']):
    col.metric(sentiment, sum(r['sentiment'] == sentiment for r in filtered))
tabs = st.tabs(['Generate review', 'Bulk Excel', 'Approval queue', 'Response history', 'Brand settings'])

with tabs[0]:
    with st.form('single'):
        a, b = st.columns(2)
        rid = a.text_input('Review ID', 'R001')
        location = b.text_input('GBP Location ID', 'store-1')
        business = a.text_input('Business Name', 'Pro Cafe Chennai')
        brand = b.text_input('Brand Name', 'Pro Cafe')
        category = a.text_input('Business Category', 'Cafe')
        reviewer = b.text_input('Reviewer Name', '')
        rating = a.slider('Star Rating', 1, 5, 5)
        review_date = b.date_input('Review Date', date.today())
        text = st.text_area('Review Text', max_chars=10000)
        submit = st.form_submit_button('Analyze and generate')
    if submit:
        def generate():
            r = Review(review_id=rid, location_id=location, business=business, brand=brand, category=category, reviewer=reviewer, rating=rating, review_date=review_date, text=text)
            return service.generate(r, settings_for(brand))
        with st.spinner('Analyzing, generating and validating…'):
            result = action(generate)
        if result:
            st.write(result['response'])
            st.json({k: result[k] for k in ['sentiment', 'language', 'score', 'warnings', 'approval']})

with tabs[1]:
    st.caption('Upload .xlsx with the nine required columns. Up to 1000 rows; each row is committed independently. Existing review IDs are not overwritten.')
    sample = 'samples/reviews.xlsx'
    if os.path.exists(sample):
        with open(sample, 'rb') as f:
            st.download_button('Download 15-review sample', f.read(), 'reviews.xlsx')
    upload = st.file_uploader('Review workbook', type=['xlsx'])
    if upload and st.button('Process workbook'):
        try:
            reviews, errors = read_reviews(upload.getvalue())
            if errors:
                st.error('Invalid rows skipped')
                st.dataframe(errors)
            progress = st.progress(0.0)
            results = []
            for i, review in enumerate(reviews):
                result = action(lambda r=review: service.generate(r, settings_for(r.brand)))
                if result:
                    results.append(result)
                progress.progress((i + 1) / len(reviews))
            st.dataframe(export_rows(results))
            st.download_button('Download batch output', workbook(export_rows(results), OUTPUT_COLUMNS), 'batch-output.xlsx')
        except Exception as exc:
            st.error(f'Workbook could not be processed: {exc}')

with tabs[2]:
    st.caption('All edits and regenerations reset approval. Safety and semantic uniqueness must be clear before approval or publication. Refresh after actions to update the dashboard.')
    if st.button('Refresh dashboard'):
        st.rerun()
    for d in filtered:
        r = d['review']
        key = f"{r['location_id']}:{r['review_id']}"
        with st.expander(f"{key} · {r['business']} · {d['approval']} · {d['guardrail']}"):
            st.write(r['text'])
            st.caption(f"{d['sentiment']} | {d['language']} | uniqueness: {d['score'] if d['score'] is not None else 'unverified'} | {d['publishing']}")
            for warning in d['warnings']:
                st.warning(warning)
            if d['error']:
                st.error(d['error'])
            edited = st.text_area('Response', d['response'], key='text:' + key)
            c = st.columns(5)
            if c[0].button('Save & revalidate', key='edit:' + key):
                if action(lambda: service.generate(Review.model_validate(r), settings_for(r['brand']), edited=edited, replace=True)):
                    st.rerun()
            if c[1].button('Regenerate', key='regen:' + key):
                if action(lambda: service.generate(Review.model_validate(r), settings_for(r['brand']), replace=True)):
                    st.rerun()
            if c[2].button('Approve', key='approve:' + key, disabled=d['guardrail'] != 'Clear'):
                action(lambda: service.decide(r['location_id'], r['review_id'], 'Approved', d['revision']))
            if c[3].button('Reject', key='reject:' + key):
                action(lambda: service.decide(r['location_id'], r['review_id'], 'Rejected', d['revision']))
            if c[4].button('Simulate publish', key='sim:' + key, disabled=d['approval'] != 'Approved'):
                action(lambda: service.publish(r['location_id'], r['review_id'], d['revision']))
            if os.getenv('ENABLE_REAL_PUBLISHING', 'false').lower() == 'true':
                confirm = st.checkbox('I authorize publishing this approved reply to GBP', key='confirm:' + key)
                if st.button('Publish to real GBP', key='real:' + key, disabled=not confirm or d['approval'] != 'Approved'):
                    action(lambda: service.publish(r['location_id'], r['review_id'], d['revision'], real=True))

with tabs[3]:
    st.dataframe(pd.DataFrame(export_rows(filtered), columns=OUTPUT_COLUMNS), use_container_width=True)
    st.download_button('Download filtered Excel output', workbook(export_rows(filtered), OUTPUT_COLUMNS), 'review-output.xlsx')
    with st.expander('Persistent response versions (including replaced replies)'):
        versions = [v for v in db.versions() if (brand_filter == 'All' or v['brand'] == brand_filter.casefold()) and (store_filter == 'All' or v['location'] == store_filter.casefold())]
        st.dataframe(versions)

with tabs[4]:
    setting_brand = st.text_input('Brand to configure', 'Pro Cafe')
    current = settings_for(setting_brand)
    with st.form('settings:' + setting_brand):
        tone = st.text_input('Brand tone', current.tone)
        guidelines = st.text_area('Brand guidelines', current.guidelines)
        templates = st.text_area('Optional style templates', current.templates)
        locality = st.text_input('Location context', current.location)
        languages = ['Auto', 'English', 'Tamil', 'Hindi']
        language = st.selectbox('Preferred language', languages, index=languages.index(current.language))
        threshold = st.slider('Similarity threshold', 0.0, 1.0, current.threshold, 0.01)
        if st.form_submit_button('Save brand settings'):
            action(lambda: db.settings(setting_brand, Settings(tone=tone, guidelines=guidelines, templates=templates, location=locality, language=language, threshold=threshold).model_dump()))
    st.caption('Settings apply to future generation and revalidation. A lower threshold rejects more similarity. Uniqueness score = 100 × (1 − maximum non-negative cosine similarity).')
