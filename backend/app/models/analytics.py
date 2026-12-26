from sqlalchemy import Column, String, Float, Text
from app.database import Base

class Geolocation(Base):
    __tablename__ = 'geolocation'

    geolocation_zip_code_prefix = Column(String, primary_key=True)
    geolocation_lat = Column(Float)
    geolocation_lng = Column(Float)
    geolocation_city = Column(String)
    geolocation_state = Column(String)

class ModelMetadata(Base):
    __tablename__ = 'model_metadata'

    model_name = Column(String, primary_key=True)
    model_version = Column(String)
    trained_at = Column(String)
    metrics = Column(Text)
    parameters = Column(Text)
    description = Column(Text)
