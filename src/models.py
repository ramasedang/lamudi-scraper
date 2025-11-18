from sqlalchemy import Column, Integer, String, Date, Float, Text, ForeignKey, DateTime
import datetime
from sqlalchemy.orm import relationship
from .database import Base

class Province(Base):
    __tablename__ = "province"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    
    # Relasi ke ListProperty
    properties = relationship("ListProperty", back_populates="province")

class ListProperty(Base):
    __tablename__ = "list_property"
    
    id = Column(Integer, primary_key=True, index=True)
    url = Column(String)
    external_id = Column(String, unique=True)  # Pastikan external_id unik
    category = Column(String(255))
    province_id = Column(Integer, ForeignKey('province.id'))
    already_scraped = Column(Integer, default=0)
    
    # Relasi ke Province
    province = relationship("Province", back_populates="properties")
    
    # Relasi ke PropertyScrape
    property_scrapes = relationship("PropertyScrape", back_populates="list_property")

class PropertyScrape(Base):
    __tablename__ = 'property_scrape'
    
    id = Column(Integer, primary_key=True, index=True)
    scrape_date = Column(DateTime, default=datetime.datetime.utcnow, nullable=True)
    scraper_source = Column(String, nullable=True)
    property_id = Column(String, nullable=True)
    property_name = Column(String, nullable=True)
    property_url = Column(String, nullable=True)
    property_image = Column(String, nullable=True)
    developer_name = Column(String, nullable=True)
    property_type = Column(String, nullable=True)
    building_type = Column(String, nullable=True)
    is_property_available = Column(String, nullable=True)
    is_under_construction = Column(String, nullable=True)
    property_description = Column(Text, nullable=True)
    property_province = Column(String, nullable=True)
    property_city = Column(String, nullable=True)
    property_district = Column(String, nullable=True)
    property_street = Column(String, nullable=True)
    property_postal_code = Column(String, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    surface_area_min = Column(Float, nullable=True)
    surface_area_max = Column(Float, nullable=True)
    building_area_min = Column(Float, nullable=True)
    building_area_max = Column(Float, nullable=True)
    number_of_floor_min = Column(Integer, nullable=True)
    number_of_floor_max = Column(Integer, nullable=True)
    bedroom_count_min = Column(Integer, nullable=True)
    bedroom_count_max = Column(Integer, nullable=True)
    restroom_count_min = Column(Integer, nullable=True)
    restroom_count_max = Column(Integer, nullable=True)
    currency_price = Column(String, nullable=True)
    min_unit_price = Column(Float, nullable=True)
    max_unit_price = Column(Float, nullable=True)
    remaining_unit = Column(Integer, nullable=True)
    certificate_type = Column(String, nullable=True)
    installment = Column(String, nullable=True)
    phone_number = Column(String, nullable=True)
    external_id = Column(String, ForeignKey('list_property.external_id'))  # ForeignKey should match the type
    
    # Relasi ke ListProperty
    list_property = relationship("ListProperty", back_populates="property_scrapes")
