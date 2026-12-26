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

from app.database import Base, engine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

REQUIRED_FILES = {
    'customers': 'olist_customers_dataset.csv',
    'orders': 'olist_orders_dataset.csv',
    'order_items': 'olist_order_items_dataset.csv',
    'products': 'olist_products_dataset.csv',
    'payments': 'olist_order_payments_dataset.csv',
    'reviews': 'olist_order_reviews_dataset.csv',
    'sellers': 'olist_sellers_dataset.csv',
    'geolocation': 'olist_geolocation_dataset.csv',
    'categories': 'product_category_name_translation.csv',
}

def validate_files(data_dir):
    logger.info(f"Validating files in {data_dir}...")
    missing_files = []
    for key, filename in REQUIRED_FILES.items():
        if not (Path(data_dir) / filename).exists():
            missing_files.append(filename)
    if missing_files:
        logger.error(f"Missing required files: {', '.join(missing_files)}")
        sys.exit(1)
    logger.info("All required files found.")

def load_raw_data(data_dir):
    logger.info("Loading raw datasets...")
    data = {}
    for key, filename in REQUIRED_FILES.items():
        filepath = Path(data_dir) / filename
        data[key] = pd.read_csv(filepath)
        logger.info(f"Loaded {key}: {len(data[key])} records")
        
        # Missing values report
        missing = data[key].isnull().sum()
        missing = missing[missing > 0]
        if not missing.empty:
            logger.info(f"Missing values in {key}:\n{missing}")
            
        # Duplicate report
        duplicates = data[key].duplicated().sum()
        if duplicates > 0:
            logger.info(f"Duplicates in {key}: {duplicates}")
            
    return data

def clean_data(data):
    logger.info("Cleaning data...")
    
    # 1. Orders: Convert dates
    date_cols = ['order_purchase_timestamp', 'order_approved_at', 
                 'order_delivered_carrier_date', 'order_delivered_customer_date', 
                 'order_estimated_delivery_date']
    for col in date_cols:
        data['orders'][col] = pd.to_datetime(data['orders'][col]).dt.strftime('%Y-%m-%d %H:%M:%S')
        
    # 2. Products: Fill missing categories and merge translation
    data['products']['product_category_name'] = data['products']['product_category_name'].fillna('unknown')
    
    # Merge translation
    merged_products = data['products'].merge(
        data['categories'], 
        on='product_category_name', 
        how='left'
    )
    merged_products['product_category_name_english'] = merged_products['product_category_name_english'].fillna(merged_products['product_category_name'])
    
    # Drop original category and rename english one
    merged_products.drop(columns=['product_category_name'], inplace=True)
    merged_products.rename(columns={'product_category_name_english': 'product_category_name'}, inplace=True)
    
    # Fix typos in column names
    merged_products.rename(columns={
        'product_name_lenght': 'product_name_length',
        'product_description_lenght': 'product_description_length'
    }, inplace=True)
    
    data['products'] = merged_products
    
    # 3. Reviews: fill missing text and scores
    data['reviews']['review_comment_title'] = data['reviews']['review_comment_title'].fillna('')
    data['reviews']['review_comment_message'] = data['reviews']['review_comment_message'].fillna('')
    data['reviews']['review_score'] = data['reviews']['review_score'].fillna(0)
    
    # Convert dates
    data['reviews']['review_creation_date'] = pd.to_datetime(data['reviews']['review_creation_date']).dt.strftime('%Y-%m-%d %H:%M:%S')
    data['reviews']['review_answer_timestamp'] = pd.to_datetime(data['reviews']['review_answer_timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')
    
    # 4. Order items: Validate non-negative prices
    data['order_items']['price'] = data['order_items']['price'].clip(lower=0)
    data['order_items']['freight_value'] = data['order_items']['freight_value'].clip(lower=0)
    
    # Date conversion
    data['order_items']['shipping_limit_date'] = pd.to_datetime(data['order_items']['shipping_limit_date']).dt.strftime('%Y-%m-%d %H:%M:%S')
    
    # 5. Geolocation: Deduplicate
    data['geolocation'] = data['geolocation'].groupby('geolocation_zip_code_prefix', as_index=False).agg({
        'geolocation_lat': 'mean',
        'geolocation_lng': 'mean',
        'geolocation_city': 'first',
        'geolocation_state': 'first'
    })
    
    return data

def save_processed_data(data, processed_dir):
    logger.info(f"Saving processed data to {processed_dir}...")
    os.makedirs(processed_dir, exist_ok=True)
    for key, df in data.items():
        if key == 'categories':
            continue # Merged into products
        df.to_csv(Path(processed_dir) / f"{key}_processed.csv", index=False)
        logger.info(f"Saved {key}_processed.csv")

def load_to_database(data):
    logger.info("Loading data to database...")
    
    # Map dictionary keys to table names
    table_map = {
        'customers': 'customers',
        'orders': 'orders',
        'order_items': 'order_items',
        'products': 'products',
        'payments': 'order_payments',
        'reviews': 'order_reviews',
        'sellers': 'sellers',
        'geolocation': 'geolocation'
    }
    
    # Ensure tables are created
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    # Bulk insert
    with engine.begin() as conn:
        for key, table_name in table_map.items():
            if key in data:
                logger.info(f"Inserting into {table_name}...")
                data[key].to_sql(table_name, con=conn, if_exists='append', index=False)
                logger.info(f"Inserted {len(data[key])} records into {table_name}.")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-dir', type=str, default='data/raw', help='Directory containing raw data')
    parser.add_argument('--processed-dir', type=str, default='data/processed', help='Directory to save processed data')
    args = parser.parse_args()
    
    data_dir = BASE_DIR / args.data_dir
    processed_dir = BASE_DIR / args.processed_dir
    
    validate_files(data_dir)
    data = load_raw_data(data_dir)
    clean_data_dict = clean_data(data)
    save_processed_data(clean_data_dict, processed_dir)
    
    try:
        load_to_database(clean_data_dict)
        logger.info("Data loading complete.")
    except Exception as e:
        logger.error(f"Error loading to database: {e}")
        
if __name__ == '__main__':
    main()
