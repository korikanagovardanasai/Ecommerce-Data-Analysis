import os
import sys
import zipfile
import subprocess
from pathlib import Path
import pandas as pd

def main():
    root_dir = Path(__file__).resolve().parent.parent
    raw_data_dir = root_dir / "data" / "raw"
    raw_data_dir.mkdir(parents=True, exist_ok=True)
    
    zip_path = root_dir / "brazilian-ecommerce.zip"
    
    expected_files = [
        "olist_customers_dataset.csv",
        "olist_geolocation_dataset.csv",
        "olist_order_items_dataset.csv",
        "olist_order_payments_dataset.csv",
        "olist_order_reviews_dataset.csv",
        "olist_orders_dataset.csv",
        "olist_products_dataset.csv",
        "olist_sellers_dataset.csv",
        "product_category_name_translation.csv"
    ]

    all_exist = all((raw_data_dir / f).exists() for f in expected_files)
    if all_exist:
        print("Dataset already downloaded and extracted.")
    else:
        print("Attempting to download dataset using Kaggle API...")
        try:
            subprocess.run(["kaggle", "datasets", "download", "-d", "olistbr/brazilian-ecommerce", "-p", str(root_dir)], check=True)
            print("Download successful. Extracting...")
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(raw_data_dir)
            
            if zip_path.exists():
                zip_path.unlink()
        except FileNotFoundError:
            print("\nError: kaggle command not found.")
            print("Please follow these steps to download the dataset:")
            print("1. Install Kaggle API: pip install kaggle")
            print("2. Set up Kaggle API credentials (kaggle.json)")
            print("   (See https://github.com/Kaggle/kaggle-api for instructions)")
            print("3. Run this script again")
            print("\nAlternatively, download manually from:")
            print("https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce")
            print(f"Extract the files to: {raw_data_dir}")
            sys.exit(1)
        except subprocess.CalledProcessError as e:
            print(f"\nError downloading from Kaggle: {e}")
            print("Please check your Kaggle API credentials.")
            sys.exit(1)

    print("\nVerifying files...")
    missing_files = []
    for f in expected_files:
        filepath = raw_data_dir / f
        if not filepath.exists():
            missing_files.append(f)
    
    if missing_files:
        print(f"Error: Missing files: {', '.join(missing_files)}")
        sys.exit(1)
        
    print("\nFiles found and row counts:")
    for f in expected_files:
        try:
            df = pd.read_csv(raw_data_dir / f)
            print(f"{f}: {len(df)} rows")
        except Exception as e:
            print(f"{f}: Error reading file - {e}")

if __name__ == "__main__":
    main()
