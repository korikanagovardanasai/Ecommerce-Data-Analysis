import os
import sys
import logging
import argparse
import pandas as pd
import numpy as np
from pathlib import Path

# Add backend to path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / 'backend'))

from app.database import engine # type: ignore

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

FEATURE_DEFINITIONS = {
    'customer_unique_id': 'Unique customer identifier',
    'recency': 'Days since last purchase (from reference date)',
    'frequency': 'Number of orders',
    'monetary': 'Total spending (sum of order values)',
    'average_order_value': 'monetary / frequency',
    'average_items_per_order': 'Total items / total orders',
    'average_freight_cost': 'Mean freight cost across all items',
    'average_review_score': 'Mean review score given by customer',
    'preferred_product_category': 'Most frequently purchased category',
    'preferred_payment_method': 'Most used payment method',
    'customer_state': 'Customer state (from most recent order)',
    'customer_city': 'Customer city (from most recent order)',
    'average_delivery_time': 'Mean days between purchase and delivery',
    'cancelled_order_count': 'Number of cancelled orders',
    'total_items': 'Total number of items purchased',
    'total_orders': 'Total number of orders',
    'total_spending': 'Same as monetary',
    'first_purchase_date': 'Date of first order',
    'last_purchase_date': 'Date of last order',
}

def load_data():
    logger.info("Loading data from database...")
    query_customers = "SELECT * FROM customers"
    query_orders = "SELECT * FROM orders"
    query_order_items = "SELECT * FROM order_items"
    query_products = "SELECT * FROM products"
    query_payments = "SELECT * FROM payments"
    query_reviews = "SELECT * FROM reviews"
    
    customers = pd.read_sql(query_customers, con=engine)
    orders = pd.read_sql(query_orders, con=engine)
    order_items = pd.read_sql(query_order_items, con=engine)
    products = pd.read_sql(query_products, con=engine)
    payments = pd.read_sql(query_payments, con=engine)
    reviews = pd.read_sql(query_reviews, con=engine)
    
    return customers, orders, order_items, products, payments, reviews

def calculate_features(customers, orders, order_items, products, payments, reviews):
    logger.info("Calculating features...")
    
    # 1. Filter delivered orders for main calculations
    delivered_orders = orders[orders['order_status'] == 'delivered'].copy()
    
    # Convert dates
    delivered_orders['order_purchase_timestamp'] = pd.to_datetime(delivered_orders['order_purchase_timestamp'])
    delivered_orders['order_delivered_customer_date'] = pd.to_datetime(delivered_orders['order_delivered_customer_date'])
    delivered_orders['delivery_time'] = (delivered_orders['order_delivered_customer_date'] - delivered_orders['order_purchase_timestamp']).dt.days
    
    # 2. Orders and Customers merge
    df = delivered_orders.merge(customers, on='customer_id', how='left')
    
    # 3. RFM Features
    # Recency
    reference_date = df['order_purchase_timestamp'].max() + pd.Timedelta(days=1)
    
    last_purchase = df.groupby('customer_unique_id')['order_purchase_timestamp'].max().reset_index()
    last_purchase['recency'] = (reference_date - last_purchase['order_purchase_timestamp']).dt.days
    last_purchase.rename(columns={'order_purchase_timestamp': 'last_purchase_date'}, inplace=True)
    
    first_purchase = df.groupby('customer_unique_id')['order_purchase_timestamp'].min().reset_index()
    first_purchase.rename(columns={'order_purchase_timestamp': 'first_purchase_date'}, inplace=True)
    
    # Frequency
    frequency = df.groupby('customer_unique_id')['order_id'].nunique().reset_index()
    frequency.rename(columns={'order_id': 'frequency'}, inplace=True)
    
    # Monetary
    payment_sum = payments.groupby('order_id')['payment_value'].sum().reset_index()
    df_payments = df.merge(payment_sum, on='order_id', how='left')
    monetary = df_payments.groupby('customer_unique_id')['payment_value'].sum().reset_index()
    monetary.rename(columns={'payment_value': 'monetary'}, inplace=True)
    
    # 4. Items Features
    item_stats = order_items.groupby('order_id').agg({
        'order_item_id': 'count',
        'freight_value': 'mean'
    }).reset_index()
    item_stats.rename(columns={'order_item_id': 'items_in_order', 'freight_value': 'avg_freight_per_order'}, inplace=True)
    
    df_items = df.merge(item_stats, on='order_id', how='left')
    
    item_features = df_items.groupby('customer_unique_id').agg({
        'items_in_order': 'sum',
        'avg_freight_per_order': 'mean'
    }).reset_index()
    item_features.rename(columns={
        'items_in_order': 'total_items',
        'avg_freight_per_order': 'average_freight_cost'
    }, inplace=True)
    
    # 5. Reviews
    review_stats = reviews.groupby('order_id')['review_score'].mean().reset_index()
    df_reviews = df.merge(review_stats, on='order_id', how='left')
    review_features = df_reviews.groupby('customer_unique_id')['review_score'].mean().reset_index()
    review_features.rename(columns={'review_score': 'average_review_score'}, inplace=True)
    
    # 6. Preferred Product Category
    items_products = order_items.merge(products, on='product_id', how='left')
    df_prod = df.merge(items_products, on='order_id', how='inner')
    
    if not df_prod.empty:
        # Find mode category per customer
        pref_cat = df_prod.groupby('customer_unique_id')['product_category_name'].agg(
            lambda x: x.mode()[0] if not x.mode().empty else 'unknown'
        ).reset_index()
        pref_cat.rename(columns={'product_category_name': 'preferred_product_category'}, inplace=True)
    else:
        pref_cat = pd.DataFrame(columns=['customer_unique_id', 'preferred_product_category'])
    
    # 7. Preferred Payment Method
    df_pay = df.merge(payments, on='order_id', how='inner')
    if not df_pay.empty:
        pref_pay = df_pay.groupby('customer_unique_id')['payment_type'].agg(
            lambda x: x.mode()[0] if not x.mode().empty else 'unknown'
        ).reset_index()
        pref_pay.rename(columns={'payment_type': 'preferred_payment_method'}, inplace=True)
    else:
        pref_pay = pd.DataFrame(columns=['customer_unique_id', 'preferred_payment_method'])
        
    # 8. Delivery Time
    delivery = df.groupby('customer_unique_id')['delivery_time'].mean().reset_index()
    delivery.rename(columns={'delivery_time': 'average_delivery_time'}, inplace=True)
    
    # 9. Location (from most recent order)
    df_sorted = df.sort_values('order_purchase_timestamp', ascending=False)
    recent_loc = df_sorted.drop_duplicates(subset=['customer_unique_id'])[['customer_unique_id', 'customer_state', 'customer_city']]
    
    # 10. Cancelled orders
    cancelled_orders = orders[orders['order_status'] == 'canceled']
    df_canc = cancelled_orders.merge(customers, on='customer_id', how='inner')
    cancelled = df_canc.groupby('customer_unique_id')['order_id'].count().reset_index()
    cancelled.rename(columns={'order_id': 'cancelled_order_count'}, inplace=True)
    
    # Merge all
    features = last_purchase.merge(first_purchase, on='customer_unique_id', how='outer')
    features = features.merge(frequency, on='customer_unique_id', how='outer')
    features = features.merge(monetary, on='customer_unique_id', how='outer')
    features = features.merge(item_features, on='customer_unique_id', how='outer')
    features = features.merge(review_features, on='customer_unique_id', how='outer')
    features = features.merge(pref_cat, on='customer_unique_id', how='outer')
    features = features.merge(pref_pay, on='customer_unique_id', how='outer')
    features = features.merge(delivery, on='customer_unique_id', how='outer')
    features = features.merge(recent_loc, on='customer_unique_id', how='outer')
    features = features.merge(cancelled, on='customer_unique_id', how='left')
    
    # Fill missing cancelled with 0
    features['cancelled_order_count'] = features['cancelled_order_count'].fillna(0)
    
    # Calculate derived metrics
    features['total_orders'] = features['frequency']
    features['total_spending'] = features['monetary']
    features['average_order_value'] = features['monetary'] / features['frequency']
    features['average_items_per_order'] = features['total_items'] / features['frequency']
    
    # Handle NaNs
    features['average_review_score'] = features['average_review_score'].fillna(0)
    features['average_delivery_time'] = features['average_delivery_time'].fillna(-1)
    features['preferred_product_category'] = features['preferred_product_category'].fillna('unknown')
    features['preferred_payment_method'] = features['preferred_payment_method'].fillna('unknown')
    
    # Convert dates to string for db
    features['last_purchase_date'] = features['last_purchase_date'].dt.strftime('%Y-%m-%d %H:%M:%S')
    features['first_purchase_date'] = features['first_purchase_date'].dt.strftime('%Y-%m-%d %H:%M:%S')
    
    return features

def calculate_rfm_segments(features):
    logger.info("Calculating RFM scores and segments...")
    
    # Quintiles
    # Recency: lower is better -> higher score
    features['rfm_r_score'] = pd.qcut(features['recency'], 5, labels=[5, 4, 3, 2, 1], duplicates='drop').astype(int)
    
    # Frequency: higher is better (many might be 1, so rank method needed)
    features['rfm_f_score'] = pd.qcut(features['frequency'].rank(method='first'), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    
    # Monetary: higher is better
    features['rfm_m_score'] = pd.qcut(features['monetary'].rank(method='first'), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    
    features['rfm_score'] = features['rfm_r_score'] * 100 + features['rfm_f_score'] * 10 + features['rfm_m_score']
    
    def get_segment(row):
        r, f, m = row['rfm_r_score'], row['rfm_f_score'], row['rfm_m_score']
        if r >= 4 and f >= 4 and m >= 4:
            return 'Champions'
        elif r >= 3 and f >= 3 and m >= 3:
            return 'Loyal Customers'
        elif r >= 4 and f >= 1 and m >= 1 and not (f >= 4 and m >= 4):
            if f <= 2:
                return 'New Customers'
            return 'Potential Loyalists'
        elif r <= 2 and f >= 3:
            if f >= 4 and m >= 4:
                return "Can't Lose Them"
            return 'At Risk'
        elif r <= 2 and f <= 2:
            return 'Lost'
        else:
            return 'Others'
            
    features['rfm_segment'] = features.apply(get_segment, axis=1)
    return features

def save_features(features, features_dir):
    logger.info(f"Saving features to {features_dir}...")
    os.makedirs(features_dir, exist_ok=True)
    features.to_csv(Path(features_dir) / 'customer_features.csv', index=False)

def load_features_to_db(features):
    logger.info("Loading features into database table `customer_features`...")
    with engine.begin() as conn:
        features.to_sql('customer_features', con=conn, if_exists='replace', index=False)
        
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--features-dir', type=str, default='data/features', help='Directory to save features')
    args = parser.parse_args()
    
    features_dir = BASE_DIR / args.features_dir
    
    try:
        customers, orders, order_items, products, payments, reviews = load_data()
        features = calculate_features(customers, orders, order_items, products, payments, reviews)
        features = calculate_rfm_segments(features)
        
        save_features(features, features_dir)
        load_features_to_db(features)
        
        logger.info("Feature engineering complete. Summary statistics:")
        logger.info(f"\n{features.describe()}")
        logger.info(f"\nRFM Segments distribution:\n{features['rfm_segment'].value_counts()}")
        
    except Exception as e:
        logger.error(f"Error during preprocessing: {e}")

if __name__ == '__main__':
    main()
