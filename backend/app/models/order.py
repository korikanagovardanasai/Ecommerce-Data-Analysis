from sqlalchemy import Column, String, Integer, Float, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Order(Base):
    __tablename__ = 'orders'

    order_id = Column(String, primary_key=True)
    customer_id = Column(String, ForeignKey('customers.customer_id'), nullable=False, index=True)
    order_status = Column(String, index=True)
    order_purchase_timestamp = Column(String, index=True)
    order_approved_at = Column(String)
    order_delivered_carrier_date = Column(String)
    order_delivered_customer_date = Column(String)
    order_estimated_delivery_date = Column(String)

    customer = relationship("Customer", back_populates="orders")
    items = relationship("OrderItem", back_populates="order")
    payments = relationship("Payment", back_populates="order")
    reviews = relationship("Review", back_populates="order")


class OrderItem(Base):
    __tablename__ = 'order_items'

    order_id = Column(String, ForeignKey('orders.order_id'), primary_key=True)
    order_item_id = Column(Integer, primary_key=True)
    product_id = Column(String, ForeignKey('products.product_id'), nullable=False, index=True)
    seller_id = Column(String, ForeignKey('sellers.seller_id'), nullable=False, index=True)
    shipping_limit_date = Column(String)
    price = Column(Float, nullable=False)
    freight_value = Column(Float)

    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")
    seller = relationship("Seller", back_populates="order_items")
