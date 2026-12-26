from sqlalchemy import Column, String, Integer, Float, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class ProductCategory(Base):
    __tablename__ = 'product_categories'

    category_name = Column(String, primary_key=True)
    category_name_english = Column(String)

    products = relationship("Product", back_populates="category")


class Product(Base):
    __tablename__ = 'products'

    product_id = Column(String, primary_key=True)
    product_category_name = Column(String, ForeignKey('product_categories.category_name'), index=True)
    product_name_length = Column(Integer)
    product_description_length = Column(Integer)
    product_photos_qty = Column(Integer)
    product_weight_g = Column(Float)
    product_length_cm = Column(Float)
    product_height_cm = Column(Float)
    product_width_cm = Column(Float)

    category = relationship("ProductCategory", back_populates="products")
    order_items = relationship("OrderItem", back_populates="product")
    popularity = relationship("ProductPopularity", back_populates="product", uselist=False)
    recommendations = relationship("Recommendation", back_populates="product")


class ProductPopularity(Base):
    __tablename__ = 'product_popularity'

    product_id = Column(String, ForeignKey('products.product_id'), primary_key=True)
    total_purchases = Column(Integer)
    total_revenue = Column(Float)

    product = relationship("Product", back_populates="popularity")


class ProductSimilarity(Base):
    __tablename__ = 'product_similarity'

    product_id = Column(String, primary_key=True, index=True)
    similar_product_id = Column(String, primary_key=True)
    similarity_score = Column(Float, nullable=False)


class Recommendation(Base):
    __tablename__ = 'recommendations'

    customer_unique_id = Column(String, ForeignKey('customer_features.customer_unique_id'), primary_key=True, nullable=False, index=True)
    product_id = Column(String, ForeignKey('products.product_id'), primary_key=True, nullable=False)
    reason = Column(String)
    rank = Column(Integer, index=True)

    feature = relationship("CustomerFeature", back_populates="recommendations")
    product = relationship("Product", back_populates="recommendations")
