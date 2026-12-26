# SAI E-Commerce Analytics Platform

An advanced e-commerce analytics and machine learning platform built to extract actionable insights from customer, product, and order data. The project leverages the **Olist Brazilian E-Commerce** dataset and integrates both predictive and generative AI to provide intelligent business analytics.

## 🚀 Features

### Core Analytics
- **Dashboard**: High-level overview of revenue, orders, customers, average order value, top categories, and review distribution.
- **Customer Profiles**: Deep dive into individual customer data, lifetime value (LTV), and purchase history.
- **Product Insights**: Detailed product performance, category rankings, and popularity statistics.
- **Reviews & Delivery Analytics**: Analysis of customer satisfaction and logistics performance across different states.

### Machine Learning & AI
- **RFM Analysis**: Automatically segments customers based on Recency, Frequency, and Monetary value.
- **Churn Prediction**: Predicts the probability of a customer returning using a Random Forest Classifier.
- **Customer Segmentation**: Clusters customers into groups using K-Means Clustering for targeted marketing.
- **Product Recommendations**: Provides personalized product suggestions for individual customers based on purchase history.
- **Generative AI Insights**: Synthesizes customer data into natural, human-readable summaries.

## 🛠️ Technology Stack

**Frontend:**
- React.js
- Tailwind CSS (Styling)
- Recharts (Data Visualization)
- Lucide React (Icons)
- Axios (API Client)

**Backend:**
- Python & FastAPI
- SQLite (Database with SQLAlchemy ORM and QueuePool for concurrency)
- Scikit-learn, Pandas, & NumPy (Machine Learning & Data Processing)

## 🏗️ Getting Started

### Prerequisites
- Node.js (v16+)
- Python (3.8+)
- SQLite

### 1. Backend Setup

Navigate to the `backend` directory and install the Python dependencies:

```bash
cd backend
pip install -r requirements.txt
```

#### Data Pipeline & ML Training
To initialize the system, download the dataset, and train the ML models, run the following scripts from the backend directory:

```bash
# 1. Download and extract the Kaggle dataset
python -m scripts.download_dataset

# 2. Load CSV data into SQLite database
python -m scripts.load_data

# 3. Clean and preprocess data for ML
python -m scripts.preprocess

# 4. Train ML Models
python -m scripts.train_segmentation
python -m scripts.train_prediction
python -m scripts.build_recommendations
python -m scripts.run_nlp
```

Start the FastAPI server:
```bash
uvicorn app.main:app --reload
```
The backend API will be available at `http://localhost:8000`.

### 2. Frontend Setup

Navigate to the `frontend` directory and install the Node dependencies:

```bash
cd frontend
npm install
```

Start the development server:
```bash
npm run dev
```
The application will be available at `http://localhost:5173` (or the port specified by your bundler).

## 📁 Project Structure

```
sai_ecommerce/
├── backend/
│   ├── app/                 # FastAPI application (routers, database config, etc.)
│   ├── scripts/             # Data ingestion and ML training scripts
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── components/      # Reusable UI components
│   │   ├── hooks/           # Custom React hooks (e.g., useApi)
│   │   ├── pages/           # Application views (Dashboard, ML Insights, etc.)
│   │   ├── services/        # API client configuration
│   │   └── utils/           # Helper functions and formatters
│   └── package.json         # Node dependencies
└── README.md
```

## ⚙️ Configuration & Health
System configurations, database connection health, and ML model statuses can be monitored directly from the **Settings** page within the application UI.
