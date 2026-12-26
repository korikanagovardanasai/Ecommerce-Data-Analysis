import pytest
import sys
from pathlib import Path
from fastapi.testclient import TestClient

# Add backend to path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / 'backend'))

from app.main import app
from app.database import init_db

# Initialize test database
init_db()

client = TestClient(app)



class TestHealthEndpoint:
    def test_root_endpoint(self):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "running"
        assert data["docs"] == "/docs"
        assert data["health"] == "/api/health"

    def test_docs_endpoints(self):
        assert client.get("/docs").status_code == 200
        assert client.get("/redoc").status_code == 200
        openapi = client.get("/openapi.json")
        assert openapi.status_code == 200
        assert "paths" in openapi.json()

    def test_health_check(self):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "database" in data
        assert "ml_models" in data
        assert "version" in data


class TestCustomerEndpoints:
    def test_get_customers(self):
        response = client.get("/api/customers")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data

    def test_get_customers_with_pagination(self):
        response = client.get("/api/customers?page=1&page_size=5")
        assert response.status_code == 200

    def test_get_customers_with_search(self):
        response = client.get("/api/customers?search=test")
        assert response.status_code == 200

    def test_get_customer_not_found(self):
        response = client.get("/api/customers/nonexistent_id")
        assert response.status_code == 404

    def test_get_customer_profile_not_found(self):
        response = client.get("/api/customers/nonexistent_id/profile")
        assert response.status_code == 404

    def test_get_customer_rfm_not_found(self):
        response = client.get("/api/customers/nonexistent_id/rfm")
        assert response.status_code == 404

    def test_get_customer_segment_not_found(self):
        response = client.get("/api/customers/nonexistent_id/segment")
        assert response.status_code == 404

    def test_get_customer_prediction_not_found(self):
        response = client.get("/api/customers/nonexistent_id/prediction")
        assert response.status_code == 404

    def test_get_customer_recommendations_not_found(self):
        response = client.get("/api/customers/nonexistent_id/recommendations")
        # Should return empty list, not 404
        assert response.status_code == 200


class TestAnalyticsEndpoints:
    def test_analytics_overview(self):
        response = client.get("/api/analytics/overview")
        assert response.status_code == 200
        data = response.json()
        assert "total_revenue" in data
        assert "total_orders" in data

    def test_analytics_revenue(self):
        response = client.get("/api/analytics/revenue")
        assert response.status_code == 200

    def test_analytics_orders(self):
        response = client.get("/api/analytics/orders")
        assert response.status_code == 200

    def test_analytics_customers(self):
        response = client.get("/api/analytics/customers")
        assert response.status_code == 200

    def test_analytics_products(self):
        response = client.get("/api/analytics/products")
        assert response.status_code == 200

    def test_analytics_categories(self):
        response = client.get("/api/analytics/categories")
        assert response.status_code == 200

    def test_analytics_payments(self):
        response = client.get("/api/analytics/payments")
        assert response.status_code == 200

    def test_analytics_delivery(self):
        response = client.get("/api/analytics/delivery")
        assert response.status_code == 200

    def test_analytics_reviews(self):
        response = client.get("/api/analytics/reviews")
        assert response.status_code == 200


class TestSegmentEndpoints:
    def test_get_segments(self):
        response = client.get("/api/segments")
        assert response.status_code == 200


class TestProductEndpoints:
    def test_get_products(self):
        response = client.get("/api/products")
        assert response.status_code == 200

    def test_get_product_not_found(self):
        response = client.get("/api/products/nonexistent_id")
        assert response.status_code == 404

    def test_get_categories(self):
        response = client.get("/api/categories")
        assert response.status_code == 200


class TestRecommendationEndpoints:
    def test_get_recommendations_not_found(self):
        response = client.get("/api/recommendations/nonexistent_id")
        # Should handle gracefully
        assert response.status_code in [200, 404]


class TestMLEndpoints:
    def test_model_performance(self):
        response = client.get("/api/ml/model-performance")
        assert response.status_code == 200
