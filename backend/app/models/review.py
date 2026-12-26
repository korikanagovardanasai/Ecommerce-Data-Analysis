from sqlalchemy import Column, String, Integer, Float, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Review(Base):
    __tablename__ = 'reviews'

    review_id = Column(String, primary_key=True)
    order_id = Column(String, ForeignKey('orders.order_id'), primary_key=True)
    review_score = Column(Integer, index=True)
    review_comment_title = Column(Text)
    review_comment_message = Column(Text)
    review_creation_date = Column(String)
    review_answer_timestamp = Column(String)

    order = relationship("Order", back_populates="reviews")


class ReviewSentiment(Base):
    __tablename__ = 'review_sentiments'

    review_id = Column(String, primary_key=True)
    sentiment = Column(String)
