import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
import joblib
import matplotlib.pyplot as plt
import seaborn as sns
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
        return pd.read_csv(csv_path)
    
    db = next(get_db())
    query = text("SELECT * FROM customer_features")
    return pd.read_sql(query, db.get_bind())

def save_to_db(df, metadata):
    db = next(get_db())
    
    pred_df = df[['customer_unique_id', 'prediction', 'probability']].copy()
    pred_df.to_sql('customer_predictions', db.get_bind(), if_exists='replace', index=False)
    
    meta_df = pd.DataFrame([metadata])
    meta_df.to_sql('model_metadata', db.get_bind(), if_exists='append', index=False)

def main():
    reports_dir = BASE_DIR / "reports"
    models_dir = BASE_DIR / "models" / "prediction"
    reports_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    df = load_data()
    if df.empty:
        print("No data available.")
        return

    # Target definition
    df['is_repeat'] = (df.get('frequency', 0) >= 2).astype(int) # type: ignore

    # Feature selection
    features = ['monetary', 'average_order_value', 'average_items_per_order', 
                'average_freight_cost', 'average_review_score', 'average_delivery_time', 
                'cancelled_order_count', 'recency']
    
    # Missing values
    X = df[features].copy()
    for col in features:
        if col in X:
            X[col] = X[col].fillna(X[col].median())
        else:
            X[col] = 0.0
            
    y = df['is_repeat']

    # Scale
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Split
    X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.2, stratify=y, random_state=42)

    # Train LR
    lr = LogisticRegression(random_state=42)
    lr.fit(X_train, y_train)
    lr_preds = lr.predict(X_test)
    lr_probs = lr.predict_proba(X_test)[:, 1]
    
    lr_f1 = f1_score(y_test, lr_preds)
    lr_auc = roc_auc_score(y_test, lr_probs)

    # Train RF
    rf = RandomForestClassifier(n_estimators=100, random_state=42)
    rf.fit(X_train, y_train)
    rf_preds = rf.predict(X_test)
    rf_probs = rf.predict_proba(X_test)[:, 1] # type: ignore

    rf_f1 = f1_score(y_test, rf_preds)
    rf_auc = roc_auc_score(y_test, rf_probs)

    # Select best
    if rf_f1 + rf_auc > lr_f1 + lr_auc:
        best_model = rf
        best_name = "RandomForest"
        preds = rf_preds
        probs = rf_probs
    else:
        best_model = lr
        best_name = "LogisticRegression"
        preds = lr_preds
        probs = lr_probs

    print(f"Best model selected: {best_name}")

    # Evaluate best
    acc = accuracy_score(y_test, preds)
    prec = precision_score(y_test, preds, zero_division=0) # type: ignore
    rec = recall_score(y_test, preds, zero_division=0) # type: ignore
    f1 = f1_score(y_test, preds, zero_division=0) # type: ignore
    auc = roc_auc_score(y_test, probs)

    summary = f"""Evaluation Summary ({best_name})
Accuracy: {acc:.4f}
Precision: {prec:.4f}
Recall: {rec:.4f}
F1 Score: {f1:.4f}
ROC-AUC: {auc:.4f}
"""
    print(summary)
    with open(reports_dir / 'prediction_report.txt', 'w') as f:
        f.write(summary)

    # Save best model
    joblib.dump(best_model, models_dir / 'prediction_model.pkl')
    joblib.dump(scaler, models_dir / 'scaler.pkl')

    # Predictions on whole dataset
    df['prediction'] = best_model.predict(X_scaled)
    df['probability'] = best_model.predict_proba(X_scaled)[:, 1] # type: ignore

    # Confusion matrix
    cm = confusion_matrix(y_test, preds)
    plt.figure(figsize=(6, 5))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues')
    plt.title('Confusion Matrix')
    plt.ylabel('Actual')
    plt.xlabel('Predicted')
    plt.savefig(reports_dir / 'confusion_matrix.png')
    plt.close()

    # Feature Importance (if RF)
    if best_name == "RandomForest":
        importances = getattr(best_model, "feature_importances_", np.zeros(len(features)))
        indices = np.argsort(importances)
        plt.figure(figsize=(10, 6))
        plt.title('Feature Importances')
        plt.barh(range(len(indices)), importances[indices], color='b', align='center')
        plt.yticks(range(len(indices)), [features[i] for i in indices]) # type: ignore
        plt.xlabel('Relative Importance')
        plt.savefig(reports_dir / 'feature_importance.png')
        plt.close()

    metadata = {
        'model_name': 'repeat_purchase_prediction',
        'model_version': '1.0',
        'trained_at': datetime.datetime.now().isoformat(),
        'metrics': f'{{"accuracy": {acc}, "precision": {prec}, "recall": {rec}, "f1_score": {f1}, "roc_auc": {auc}}}',
        'parameters': f'{{"model_type": "{best_name}"}}',
        'description': 'Predicts whether a customer will make a repeat purchase.'
    }

    try:
        save_to_db(df, metadata)
        print("Successfully saved to database.")
    except Exception as e:
        print(f"Database save failed: {e}")

if __name__ == "__main__":
    main()
