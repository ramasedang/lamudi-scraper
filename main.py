#!/usr/bin/env python3
"""
Main entry point for the Property Scraper application.
"""

import argparse
import os
import sys
from pathlib import Path

# Add src to the Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.database.seed import seed_provinces
from src.scrapers.lamudi_scraper import get_listingv2, get_detail_main
from src.database import engine, Base

def setup_database():
    """Initialize the database with all tables."""
    print("Setting up database...")
    Base.metadata.create_all(bind=engine)
    print("Database setup complete.")

def seed_database():
    """Seed the database with initial data (provinces)."""
    print("Seeding database with provinces...")
    seed_provinces()
    print("Database seeding complete.")

def scrape_listings(province_id_start=0):
    """Scrape property listings from Lamudi starting from a specific province ID."""
    print(f"Scraping listings starting from province ID {province_id_start}...")
    get_listingv2(province_id_start)
    print("Listings scraping complete.")

def scrape_property_details(category="rumah"):
    """Scrape detailed information for properties of a specific category."""
    print(f"Scraping property details for category: {category}...")
    get_detail_main(category)
    print("Property details scraping complete.")

def push_data_to_bigquery():
    """Push scraped data to BigQuery."""
    print("Pushing data to BigQuery...")
    
    # Import the logic from bigquery_push.py directly
    import os
    from google.cloud import bigquery
    from src.models import PropertyScrape
    from src.database import get_session
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from contextlib import contextmanager
    from datetime import datetime
    
    # Configure logging
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    # Google Cloud credentials
    BASE_DIR = os.path.dirname(os.path.realpath(__file__))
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
    
    print("Data push to BigQuery complete.")

def main():
    parser = argparse.ArgumentParser(description="Property Scraper Application")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Setup command
    setup_parser = subparsers.add_parser("setup", help="Setup database and initial data")
    setup_parser.add_argument("--seed", action="store_true", help="Seed database with provinces")

    # Scrape commands
    scrape_parser = subparsers.add_parser("scrape", help="Scrape property data")
    scrape_subparsers = scrape_parser.add_subparsers(dest="scrape_command", help="Scraping options")
    
    listings_parser = scrape_subparsers.add_parser("listings", help="Scrape property listings")
    listings_parser.add_argument("--province-id-start", type=int, default=0, help="Starting province ID")
    
    details_parser = scrape_subparsers.add_parser("details", help="Scrape property details")
    details_parser.add_argument("--category", default="rumah", help="Property category (rumah, apartemen, etc.)")

    # Push command
    push_parser = subparsers.add_parser("push", help="Push data to BigQuery")

    args = parser.parse_args()

    if args.command == "setup":
        setup_database()
        if args.seed:
            seed_database()
    elif args.command == "scrape":
        if args.scrape_command == "listings":
            scrape_listings(args.province_id_start)
        elif args.scrape_command == "details":
            scrape_property_details(args.category)
        else:
            scrape_parser.print_help()
    elif args.command == "push":
        push_data_to_bigquery()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()