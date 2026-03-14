from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from database import engine, get_db, Base
from models import Item
from schemas import ItemResponse

# Buat tabel di database
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Items API",
    description="API CRUD sederhana untuk mengelola items menggunakan FastAPI dan SQLAlchemy.",
    version="1.0.0",
)


def seed_data(db: Session) -> None:
    """Isi database dengan data awal jika tabel items masih kosong."""
    if db.query(Item).count() == 0:
        sample_items = [
            Item(name="Laptop", description="Laptop gaming 16GB RAM", price=15_000_000),
            Item(name="Mouse", description="Mouse wireless ergonomis", price=350_000),
            Item(name="Keyboard", description="Keyboard mekanikal RGB", price=1_200_000),
            Item(name="Monitor", description="Monitor 27 inch 4K", price=5_500_000),
            Item(name="Headset", description="Headset noise-cancelling", price=2_800_000),
        ]
        db.add_all(sample_items)
        db.commit()


@app.on_event("startup")
def on_startup() -> None:
    """Seed data saat aplikasi pertama kali dijalankan."""
    from database import SessionLocal

    db = SessionLocal()
    try:
        seed_data(db)
    finally:
        db.close()


@app.get("/items/", response_model=list[ItemResponse], tags=["Items"])
def get_items(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Mengambil semua items dari database."""
    items = db.query(Item).offset(skip).limit(limit).all()
    return items


@app.get("/items/{item_id}", response_model=ItemResponse, tags=["Items"])
def get_item(item_id: int, db: Session = Depends(get_db)):
    """Mengambil satu item berdasarkan ID."""
    item = db.query(Item).filter(Item.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")
    return item
