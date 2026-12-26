import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import joblib
import matplotlib.pyplot as plt
import datetime

# Setup paths
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / 'backend'))

# Import DB
from app.database import get_db # type: ignore
from sqlalchemy import text

def load_data():
    csv_path = BASE_DIR / "data" / "features" / "customer_features.csv"
    if csv_path.exists():
        print(f"Loading data from {csv_path}")
        return pd.read_csv(csv_path)
    
    print("Loading data from database...")
    db = next(get_db())
    query = text("SELECT * FROM customer_features")
    df = pd.read_sql(query, db.get_bind())
    return df

def save_to_db(df, model_metadata):
    db = next(get_db())
    # Save segments
    segment_df = df[['customer_unique_id', 'segment_id', 'segment_name', 'recency', 'frequency', 'monetary']].copy()
    segment_df.to_sql('customer_segments', db.get_bind(), if_exists='replace', index=False)
    
    # Save metadata
    meta_df = pd.DataFrame([model_metadata])
    meta_df.to_sql('model_metadata', db.get_bind(), if_exists='append', index=False)

def main():
    # Setup directories
    reports_dir = BASE_DIR / "reports"
    models_dir = BASE_DIR / "models" / "segmentation"
    reports_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    df = load_data()
    if df.empty:
        print("No data available for segmentation.")
        return

    features = ['recency', 'frequency', 'monetary', 'average_order_value', 'average_review_score', 'average_delivery_time']
    
    # Fill missing
    df_features = df[features].copy()
    for col in features:
        if col in df_features:
            df_features[col] = df_features[col].fillna(df_features[col].median())
        else:
            df_features[col] = 0.0 # if missing completely

    # Skewness handling
    skew_cols = ['monetary', 'average_order_value']
    for col in skew_cols:
        if col in df_features:
            df_features[col] = np.log1p(df_features[col])

    # Outlier handling (1st-99th percentile)
    for col in features:
        q_low = df_features[col].quantile(0.01)
        q_hi  = df_features[col].quantile(0.99)
        df_features[col] = df_features[col].clip(q_low, q_hi)

    # Scaling
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df_features)

    # Determine K
    inertias = []
    sil_scores = []
    k_range = range(2, 11)
    
    for k in k_range:
        kmeans = KMeans(n_clusters=k, random_state=42, n_init=10) # type: ignore
        kmeans.fit(X_scaled)
        inertias.append(kmeans.inertia_)
        sil_scores.append(silhouette_score(X_scaled, kmeans.labels_, sample_size=10000))
        
    best_k = k_range[np.argmax(sil_scores)]
    if best_k < 3:
        best_k = 4 # default sensible

    print(f"Best K selected: {best_k}")

    # Plot
    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax1.plot(k_range, inertias, 'bo-')
    ax1.set_xlabel('k')
    ax1.set_ylabel('Inertia', color='b')
    ax2 = ax1.twinx()
    ax2.plot(k_range, sil_scores, 'rs-')
    ax2.set_ylabel('Silhouette Score', color='r')
    plt.title('Elbow Method and Silhouette Score')
    plt.savefig(reports_dir / 'segmentation_elbow.png')
    plt.close()

    # Final model
    final_kmeans = KMeans(n_clusters=best_k, random_state=42, n_init=10) # type: ignore
    df['segment_id'] = final_kmeans.fit_predict(X_scaled)
    
    # Analysis for business labels
    centroids = scaler.inverse_transform(final_kmeans.cluster_centers_)
    centroid_df = pd.DataFrame(centroids, columns=features)
    
    overall_means = df_features.mean()
    
    def get_label(row):
        # Heuristics based on unscaled centroids roughly transformed back
        if row['recency'] < overall_means['recency'] and row['frequency'] > overall_means['frequency'] and row['monetary'] > overall_means['monetary']:
            return "High-Value Loyal"
        elif row['recency'] > overall_means['recency'] and row['frequency'] < overall_means['frequency']:
            return "Inactive"
        elif row['recency'] < overall_means['recency'] and row['frequency'] <= overall_means['frequency']:
            return "New Customers"
        elif row['recency'] > overall_means['recency'] and row['frequency'] > overall_means['frequency']:
            return "At-Risk"
        return "Regular Customers"

    labels_map = {i: get_label(row) for i, row in centroid_df.iterrows()}
    df['segment_name'] = df['segment_id'].map(labels_map) # type: ignore

    # Save models
    joblib.dump(final_kmeans, models_dir / 'kmeans_model.pkl')
    joblib.dump(scaler, models_dir / 'scaler.pkl')

    # Profile
    profile = df.groupby(['segment_id', 'segment_name']).agg(
        count=('customer_unique_id', 'count'),
        avg_recency=('recency', 'mean'),
        avg_frequency=('frequency', 'mean'),
        avg_monetary=('monetary', 'mean')
    ).reset_index()
    
    print("\nCluster Profile:")
    print(profile)
    profile.to_csv(reports_dir / 'segment_profiles.csv', index=False)

    metadata = {
        'model_name': 'kmeans_segmentation',
        'model_version': '1.0',
        'trained_at': datetime.datetime.now().isoformat(),
        'metrics': f'{{"best_k": {best_k}}}',
        'parameters': f'{{"model_type": "KMeans", "features": "{",".join(features)}" }}',
        'description': 'Segments customers using RFM and KMeans.'
    }

    try:
        save_to_db(df, metadata)
        print("Successfully saved to database.")
    except Exception as e:
        print(f"Database save failed (might not be initialized): {e}")

if __name__ == "__main__":
    main()
