from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import engine, get_db, Base
from models import Item, User
from schemas import ItemCreate, ItemResponse, UserCreate, UserResponse, Token
from auth import hash_password, verify_password, create_access_token, get_current_user, require_admin

# Buat tabel di database
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Items API",
    description="API CRUD dengan autentikasi JWT dan RBAC menggunakan FastAPI dan SQLAlchemy.",
    version="2.0.0",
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


# ============================= AUTH ENDPOINTS ==============================

@app.post("/auth/register", response_model=UserResponse, status_code=201, tags=["Auth"])
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Registrasi user baru."""
    existing = db.query(User).filter(User.username == user_data.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username sudah terdaftar")

    new_user = User(
        username=user_data.username,
        hashed_password=hash_password(user_data.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.post("/auth/login", response_model=Token, tags=["Auth"])
def login(user_data: UserCreate, db: Session = Depends(get_db)):
    """Login dan dapatkan JWT token."""
    user = db.query(User).filter(User.username == user_data.username).first()
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username atau password salah",
        )

    token = create_access_token(data={"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}


# ============================= ITEMS ENDPOINTS =============================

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


@app.post("/items/", response_model=ItemResponse, status_code=201, tags=["Items"])
def create_item(
    item_data: ItemCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Membuat item baru (hanya admin)."""
    new_item = Item(**item_data.model_dump())
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return new_item


@app.put("/items/{item_id}", response_model=ItemResponse, tags=["Items"])
def update_item(
    item_id: int,
    item_data: ItemCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Mengupdate item berdasarkan ID (hanya admin)."""
    item = db.query(Item).filter(Item.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")

    for key, value in item_data.model_dump().items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)
    return item


@app.delete("/items/{item_id}", tags=["Items"])
def delete_item(
    item_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Menghapus item berdasarkan ID (hanya admin)."""
    item = db.query(Item).filter(Item.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")

    db.delete(item)
    db.commit()
    return {"detail": "Item berhasil dihapus"}
