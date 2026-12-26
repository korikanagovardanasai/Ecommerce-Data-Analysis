from sqlalchemy import Column, String
from sqlalchemy.orm import relationship
from app.database import Base

class Seller(Base):
    __tablename__ = 'sellers'

    seller_id = Column(String, primary_key=True)
    seller_zip_code_prefix = Column(String)
    seller_city = Column(String)
    seller_state = Column(String)

    order_items = relationship("OrderItem", back_populates="seller")
