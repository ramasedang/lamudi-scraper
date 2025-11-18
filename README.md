# Property Scraper

A Python-based web scraping tool designed to collect property data from Indonesian real estate websites. The project extracts property listings, details, and analyzes mortgage calculations.

## Project Structure

```
property_scraper/
├── config/
│   └── .env                  # Environment variables configuration
├── src/
│   ├── __init__.py
│   ├── calculator.py         # Mortgage calculation utilities
│   ├── database.py           # Database connection and session management
│   ├── models.py             # SQLAlchemy ORM models
│   ├── database/
│   │   ├── __init__.py
│   │   └── seed.py           # Database seeding script for provinces
│   ├── scrapers/
│   │   ├── __init__.py
│   │   ├── lamudi_scraper.py # Lamudi website scraper
│   │   └── nine9co_scraper.py # 99.co website scraper (in development)
│   └── data_pipeline/
│       ├── __init__.py
│       └── bigquery_push.py  # Script to push data to Google BigQuery
├── data/
│   ├── raw/
│   │   └── listings/         # Raw scraped listing data
│   └── processed/             # Processed data output
├── tests/                    # Test files (to be created)
├── main.py                   # Main entry point for the application
├── calculate_mortgage.py     # Mortgage calculation script
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

## Features

- **Multi-platform Scraping**: Scrapes property data from major Indonesian real estate websites
- **Data Storage**: Uses SQLite database with SQLAlchemy ORM for structured data storage
- **Mortgage Calculator**: Implements Indonesian KPR (mortgage) calculations
- **Data Pipeline**: Supports exporting data to Google BigQuery for analytics
- **Structured Data**: Organizes property details including location, pricing, and specifications

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd property_scraper
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp config/.env.example config/.env
# Edit config/.env with your configuration
```

5. Initialize the database:
```bash
python main.py setup --seed
```

## Usage

### Using the main entry point:

1. **Setup and initialize database with province data:**
```bash
python main.py setup --seed
```

2. **Scrape property listings:**
```bash
# Scrape all listings
python main.py scrape listings

# Scrape starting from specific province ID
python main.py scrape listings --province-id-start 5
```

3. **Scrape property details:**
```bash
# Scrape details for houses (default category)
python main.py scrape details

# Scrape details for apartments
python main.py scrape details --category apartemen
```

4. **Push data to BigQuery:**
```bash
python main.py push
```

### Using individual modules:

1. **Calculate mortgage payments:**
```bash
python calculate_mortgage.py
```

2. **Seed the database with provinces:**
```bash
python -m src.database.seed
```

3. **Run specific scrapers:**
```bash
python -m src.scrapers.lamudi_scraper
```

## Data Models

The application uses three main data models:

1. **Province**: Represents Indonesian provinces
2. **ListProperty**: Stores property listing URLs and metadata
3. **PropertyScrape**: Contains detailed property information including:
   - Location details (province, city, district, coordinates)
   - Property specifications (area, rooms, floors)
   - Pricing information
   - Contact details
   - Property descriptions

## Configuration

The application uses environment variables for configuration. Create a `.env` file in the `config/` directory:

```
# Database Configuration
DATABASE_URL=sqlite:///./property.db

# Scraping Configuration
MAX_WORKERS=3
BATCH_SIZE=1000

# BigQuery Configuration
GOOGLE_APPLICATION_CREDENTIALS=./config/key.json
BIGQUERY_TABLE_ID=your-project.your-dataset.property_table
```

## Google BigQuery Integration

To enable BigQuery integration:

1. Create a Google Cloud service account and download the JSON key file
2. Place the key file in the `config/` directory as `key.json`
3. Update the `BIGQUERY_TABLE_ID` environment variable with your table ID
4. Run the data push script to export scraped data

## Development

The project follows a modular structure with separate concerns:
- Scrapers in `src/scrapers/` handle website-specific extraction logic
- Database models and operations in `src/database/`
- Data processing and export in `src/data_pipeline/`

### Adding New Scrapers

1. Create a new scraper file in `src/scrapers/`
2. Implement the scraping logic following the existing pattern
3. Use the shared database models and session management
4. Import and use the new scraper in the main entry point

## Dependencies

Key dependencies include:
- SQLAlchemy: ORM and database operations
- hrequests: HTTP requests with advanced features
- BeautifulSoup4: HTML parsing
- nodriver: Browser automation for JavaScript-heavy sites
- json-repair: JSON data cleaning and repair
- google-cloud-bigquery: BigQuery integration

## License

[Add your license information here]

## Contributing

[Add contribution guidelines here]