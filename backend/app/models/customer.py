from sqlalchemy import Column, String, Integer, Float, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Customer(Base):
    __tablename__ = 'customers'

    customer_id = Column(String, primary_key=True)
    customer_unique_id = Column(String, nullable=False, index=True)
    customer_zip_code_prefix = Column(String)
    customer_city = Column(String)
    customer_state = Column(String, index=True)

    orders = relationship("Order", back_populates="customer")


class CustomerFeature(Base):
    __tablename__ = 'customer_features'

    customer_unique_id = Column(String, primary_key=True)
    recency = Column(Integer)
    frequency = Column(Integer)
    monetary = Column(Float)
    average_order_value = Column(Float)
    average_items_per_order = Column(Float)
    average_freight_cost = Column(Float)
    average_review_score = Column(Float)
    preferred_product_category = Column(String)
    preferred_payment_method = Column(String)
    customer_state = Column(String, index=True)
    customer_city = Column(String)
    average_delivery_time = Column(Float)
    cancelled_order_count = Column(Integer, default=0)
    total_items = Column(Integer)
    total_orders = Column(Integer)
    total_spending = Column(Float)
    first_purchase_date = Column(String)
    last_purchase_date = Column(String)
    rfm_r_score = Column(Integer)
    rfm_f_score = Column(Integer)
    rfm_m_score = Column(Integer)
    rfm_score = Column(Integer)
    rfm_segment = Column(String, index=True)

    segment = relationship("CustomerSegment", back_populates="feature", uselist=False)
    prediction = relationship("CustomerPrediction", back_populates="feature", uselist=False)
    recommendations = relationship("Recommendation", back_populates="feature")


class CustomerSegment(Base):
    __tablename__ = 'customer_segments'

    customer_unique_id = Column(String, ForeignKey('customer_features.customer_unique_id'), primary_key=True)
    segment_id = Column(Integer, nullable=False, index=True)
    segment_label = Column(String)
    recency = Column(Float)
    frequency = Column(Float)
    monetary = Column(Float)

    feature = relationship("CustomerFeature", back_populates="segment")


class CustomerPrediction(Base):
    __tablename__ = 'customer_predictions'

    customer_unique_id = Column(String, ForeignKey('customer_features.customer_unique_id'), primary_key=True)
    prediction = Column(Integer)
    probability = Column(Float)

    feature = relationship("CustomerFeature", back_populates="prediction")
