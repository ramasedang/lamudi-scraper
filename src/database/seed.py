# src/database/seed.py
from sqlalchemy.orm import Session
from ..database import engine, SessionLocal, Base, get_session
from ..models import Province

# List of all provinces in Indonesia
provinces = [
    "Aceh", "Sumatera Utara", "Sumatera Barat", "Riau", "Kepulauan Riau",
    "Jambi", "Sumatera Selatan", "Bangka Belitung", "Bengkulu", "Lampung",
    "Jakarta", "Jawa Barat", "Banten", "Jawa Tengah", "Yogyakarta",
    "Jawa Timur", "Bali", "Nusa Tenggara Barat", "Nusa Tenggara Timur",
    "Kalimantan Barat", "Kalimantan Tengah", "Kalimantan Selatan",
    "Kalimantan Timur", "Kalimantan Utara", "Sulawesi Utara", "Gorontalo",
    "Sulawesi Tengah", "Sulawesi Barat", "Sulawesi Selatan", "Sulawesi Tenggara",
    "Maluku", "Maluku Utara", "Papua Barat", "Papua", "Papua Tengah",
    "Papua Pegunungan", "Papua Selatan", "Papua Barat Daya"
]

def seed_provinces():
    with get_session() as session:
        for province_name in provinces:
            # Convert to lower case and replace spaces with hyphens
            formatted_name = province_name.lower().replace(" ", "-")
            province = Province(name=formatted_name)
            session.add(province)
        session.commit()

if __name__ == "__main__":
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Seed provinces data
    seed_provinces()
    print("Seeding completed!")