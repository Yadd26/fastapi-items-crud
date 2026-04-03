from sqlalchemy import Column, Integer, String, Float

from database import Base


class Item(Base):
    """Model SQLAlchemy untuk tabel items."""

    __tablename__ = "items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    price = Column(Float, nullable=False)


class User(Base):
    """Model SQLAlchemy untuk tabel users."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="user")  # "user" atau "admin"
