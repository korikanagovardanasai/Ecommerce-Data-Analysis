from sqlalchemy import Column, String, Integer, Float, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Payment(Base):
    __tablename__ = 'payments'

    order_id = Column(String, ForeignKey('orders.order_id'), primary_key=True)
    payment_sequential = Column(Integer, primary_key=True)
    payment_type = Column(String, index=True)
    payment_installments = Column(Integer)
    payment_value = Column(Float)

    order = relationship("Order", back_populates="payments")
