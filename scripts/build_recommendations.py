import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.metrics.pairwise import cosine_similarity
import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / 'backend'))

from app.database import get_db # type: ignore
from sqlalchemy import text

def load_data():
    db = next(get_db())
    orders = pd.read_sql("SELECT order_id, customer_id FROM orders", db.get_bind())
    order_items = pd.read_sql("SELECT order_id, product_id, price FROM order_items", db.get_bind())
    products = pd.read_sql("SELECT product_id, product_category_name FROM products", db.get_bind())
    customers = pd.read_sql("SELECT customer_id, customer_unique_id FROM customers", db.get_bind())
    return orders, order_items, products, customers

def save_popularity(pop_df, db):
    pop_df.to_sql('product_popularity', db.get_bind(), if_exists='replace', index=False)

def save_similarity(sim_df, db):
    sim_df.to_sql('product_similarity', db.get_bind(), if_exists='replace', index=False)

def save_recommendations(rec_df, db):
    rec_df.to_sql('recommendations', db.get_bind(), if_exists='replace', index=False)

def save_metadata(metadata, db):
    meta_df = pd.DataFrame([metadata])
    meta_df.to_sql('model_metadata', db.get_bind(), if_exists='append', index=False)

def main():
    try:
        orders, order_items, products, customers = load_data()
    except Exception as e:
        print(f"Failed to load data from DB: {e}")
        return

    db = next(get_db())

    # Merge to get customer_unique_id and product_id
    df = order_items.merge(orders, on='order_id').merge(customers, on='customer_id')
    df = df.merge(products, on='product_id', how='left')
    
    # 1. Popularity
    popularity = df.groupby('product_id').agg(
        total_purchases=('order_id', 'count'),
        total_revenue=('price', 'sum')
    ).reset_index().sort_values('total_purchases', ascending=False)
    
    save_popularity(popularity, db)
    
    # 2. Similarity (content based on category - simplified)
    product_features = pd.get_dummies(products['product_category_name'].fillna('unknown'))
    sim_matrix = cosine_similarity(product_features)
    
    sim_records = []
    prod_ids = products['product_id'].values
    for i in range(len(prod_ids)):
        sims = sim_matrix[i]
        top_indices = np.argsort(sims)[::-1][1:51] # top 50 excl self
        for j in top_indices:
            if sims[j] > 0.1:
                sim_records.append({
                    'product_id': prod_ids[i],
                    'similar_product_id': prod_ids[j],
                    'similarity_score': sims[j]
                })
    
    sim_df = pd.DataFrame(sim_records)
    save_similarity(sim_df, db)
    
    # 3. Recommendations
    history = df.groupby('customer_unique_id')['product_id'].apply(set).to_dict()
    cat_pref = df.groupby('customer_unique_id')['product_category_name'].agg(lambda x: x.value_counts().index[0] if len(x)>0 else None).to_dict()
    
    top_popular = popularity['product_id'].head(20).tolist()
    
    recs = []
    unique_customers = df['customer_unique_id'].unique()
    
    # Build maps for fast lookup
    sim_map = sim_df.groupby('product_id').apply(lambda x: list(zip(x['similar_product_id'], x['similarity_score']))).to_dict()
    pop_by_cat = df.groupby(['product_category_name', 'product_id']).size().reset_index(name='count').sort_values('count', ascending=False)
    cat_pop_map = pop_by_cat.groupby('product_category_name')['product_id'].apply(list).to_dict()

    for cust in unique_customers:
        purchased = history.get(cust, set())
        candidates = {}
        
        # Similar to purchased
        for pid in purchased:
            for sim_pid, score in sim_map.get(pid, []):
                if sim_pid not in purchased:
                    candidates[sim_pid] = candidates.get(sim_pid, 0) + score
                    
        # Popular in preferred category
        pref = cat_pref.get(cust)
        if pref and pref in cat_pop_map:
            for pid in cat_pop_map[pref][:20]:
                if pid not in purchased:
                    candidates[pid] = candidates.get(pid, 0) + 0.5 # flat score
                    
        # Sort and select top 20
        sorted_cands = sorted(candidates.items(), key=lambda x: x[1], reverse=True)[:20]
        selected_pids = [p[0] for p in sorted_cands]
        
        # Fallback to popular
        if len(selected_pids) < 20:
            for pid in top_popular:
                if pid not in purchased and pid not in selected_pids:
                    selected_pids.append(pid)
                if len(selected_pids) == 20:
                    break
                    
        # Create records
        for rank, pid in enumerate(selected_pids, 1):
            reason = "Similar to products you've purchased" if pid in candidates else "Trending product"
            recs.append({
                'customer_unique_id': cust,
                'product_id': pid,
                'rank': rank,
                'reason': reason
            })
            
    rec_df = pd.DataFrame(recs)
    save_recommendations(rec_df, db)
    
    metadata = {
        'model_name': 'hybrid_recommender',
        'model_version': '1.0',
        'trained_at': datetime.datetime.now().isoformat(),
        'metrics': '{}',
        'parameters': '{"model_type": "Hybrid Content/Popularity"}',
        'description': 'Hybrid recommender system.'
    }
    save_metadata(metadata, db)
    
    avg_recs = len(rec_df) / len(unique_customers) if len(unique_customers) > 0 else 0
    print(f"Total customers with recommendations: {len(unique_customers)}")
    print(f"Average recommendations per customer: {avg_recs:.2f}")

if __name__ == "__main__":
    main()
