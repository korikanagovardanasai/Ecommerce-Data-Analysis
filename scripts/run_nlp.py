import os
import sys
import re
import pandas as pd
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / 'backend'))

from app.database import get_db
from sqlalchemy import text

def clean_text(text_str):
    if not isinstance(text_str, str):
        return ""
    text_str = text_str.lower()
    text_str = re.sub(r'[^\w\s]', '', text_str)
    text_str = re.sub(r'\s+', ' ', text_str).strip()
    return text_str

def get_sentiment(score):
    if score >= 4:
        return 'positive'
    elif score == 3:
        return 'neutral'
    else:
        return 'negative'

def main():
    reports_dir = BASE_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        db = next(get_db())
        query = text("SELECT review_id, review_score, review_comment_message FROM order_reviews WHERE review_comment_message IS NOT NULL AND review_comment_message != ''")
        df = pd.read_sql(query, db.get_bind())
    except Exception as e:
        print(f"Failed to load reviews from DB: {e}")
        return

    if df.empty:
        print("No reviews with text found.")
        return

    # Clean and sentiment
    df['cleaned_text'] = df['review_comment_message'].apply(clean_text)
    df = df[df['cleaned_text'] != '']
    df['sentiment'] = df['review_score'].apply(get_sentiment)

    # TF-IDF
    vectorizer = TfidfVectorizer(max_features=100, stop_words=None) # Can add pt stop words if available
    
    pos_reviews = df[df['sentiment'] == 'positive']['cleaned_text']
    neg_reviews = df[df['sentiment'] == 'negative']['cleaned_text']
    
    top_terms = []
    
    if len(pos_reviews) > 0:
        X_pos = vectorizer.fit_transform(pos_reviews)
        scores = zip(vectorizer.get_feature_names_out(), np.asarray(X_pos.sum(axis=0)).ravel()) # type: ignore
        sorted_pos = sorted(scores, key=lambda x: x[1], reverse=True)[:20]
        for term, score in sorted_pos:
            top_terms.append({'term': term, 'sentiment': 'positive', 'score': score})
            
    if len(neg_reviews) > 0:
        X_neg = vectorizer.fit_transform(neg_reviews)
        scores = zip(vectorizer.get_feature_names_out(), np.asarray(X_neg.sum(axis=0)).ravel()) # type: ignore
        sorted_neg = sorted(scores, key=lambda x: x[1], reverse=True)[:20]
        for term, score in sorted_neg:
            top_terms.append({'term': term, 'sentiment': 'negative', 'score': score})

    terms_df = pd.DataFrame(top_terms)
    if not terms_df.empty:
        terms_df.to_csv(reports_dir / 'review_terms.csv', index=False)

    # Save to DB
    res_df = df[['review_id', 'sentiment']].copy()
    try:
        res_df.to_sql('review_sentiments', db.get_bind(), if_exists='replace', index=False)
        print("Saved sentiment results to database.")
    except Exception as e:
        print(f"Failed to save to DB: {e}")

    # Summary
    print("\nSentiment Summary:")
    print(df['sentiment'].value_counts())
    
    print("\nTop Positive Terms:")
    print(terms_df[terms_df['sentiment'] == 'positive'].head(5) if not terms_df.empty else "None")
    
    print("\nTop Negative Terms:")
    print(terms_df[terms_df['sentiment'] == 'negative'].head(5) if not terms_df.empty else "None")

if __name__ == "__main__":
    import numpy as np # for tfidf summation
    main()
