import os
import logging
from google.cloud import bigquery
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from contextlib import contextmanager
from ..models import PropertyScrape  # Import your SQLAlchemy models
from datetime import datetime
from ..database import get_session

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Google Cloud credentials
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = os.path.join(BASE_DIR, "config", "key.json")

# BigQuery client
client = bigquery.Client()

# Batch insert configuration
BATCH_SIZE = 1000  # Number of rows to insert per batch

# SQLite connection setup
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./property.db")
engine = create_engine(DATABASE_URL)

@contextmanager
def get_sqlite_session():
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()

def fetch_data_from_sqlite(offset, limit):
    with get_sqlite_session() as session:
        data = session.query(PropertyScrape).offset(offset).limit(limit).all()
        return data
from dateutil import parser

def serialize_datetime(obj):
    if isinstance(obj, datetime):
        # Format datetime to 'YYYY-MM-DD'
        return obj.strftime('%Y-%m-%d')
    raise TypeError(f"Type {obj} not serializable")


def transform_data(data):
    transformed_data = []
    for item in data:
        transformed_data.append({
            "scrape_date": serialize_datetime(item.scrape_date),
            "scraper_source": item.scraper_source,
            "property_id": item.property_id,
            "property_name": item.property_name,
            "property_url": item.property_url,
            "property_image": item.property_image,
            "developer_name": item.developer_name,
            "property_type": item.property_type,
            "building_type": item.building_type,
            "is_property_available": item.is_property_available,
            "is_under_construction": item.is_under_construction,
            "property_description": item.property_description,
            "property_province": item.property_province,
            "property_city": item.property_city,
            "property_district": item.property_district,
            "property_street": item.property_street,
            "property_postal_code": item.property_postal_code,
            "latitude": item.latitude,
            "longitude": item.longitude,
            "surface_area_min": item.surface_area_min,
            "surface_area_max": item.surface_area_max,
            "building_area_min": item.building_area_min,
            "building_area_max": item.building_area_max,
            "number_of_floor_min": item.number_of_floor_min,
            "number_of_floor_max": item.number_of_floor_max,
            "bedroom_count_min": item.bedroom_count_min,
            "bedroom_count_max": item.bedroom_count_max,
            "restroom_count_min": item.restroom_count_min,
            "restroom_count_max": item.restroom_count_max,
            "currency_price": item.currency_price,
            "min_unit_price": item.min_unit_price,
            "max_unit_price": item.max_unit_price,
            "remaining_unit": item.remaining_unit,
            "certificate_type": item.certificate_type,
            "installment": item.installment,
            "phone_number": item.phone_number,
            "external_id": item.external_id,
        })
    return transformed_data


def batch_insert_rows(table_id, rows):
    errors = client.insert_rows_json(table_id, rows)
    if errors:
        logger.error(f"Errors occurred while inserting rows: {errors}")
    else:
        logger.info(f"Inserted {len(rows)} rows into {table_id}")

if __name__ == "__main__":
    # Define your BigQuery table ID
    table_id = os.getenv("BIGQUERY_TABLE_ID", "profound-surge-368421.seo.property_intel")

    offset = 0

    while True:
        # Fetch data from SQLite in batches
        data = fetch_data_from_sqlite(offset, BATCH_SIZE)
        if not data:
            break

        # Transform data to match BigQuery schema
        transformed_data = transform_data(data)

        # Insert the batch into BigQuery
        batch_insert_rows(table_id, transformed_data)

        offset += BATCH_SIZE