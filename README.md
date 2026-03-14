# FastAPI Items CRUD API

API CRUD sederhana menggunakan **FastAPI**, **SQLAlchemy**, dan **SQLite**.

## Fitur

- `GET /items/` — Mengambil semua items
- `GET /items/{id}` — Mengambil item berdasarkan ID
- Validasi output menggunakan **Pydantic**
- Database **SQLite** dengan seed data otomatis

## Cara Menjalankan

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

Buka Swagger UI di: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## Tech Stack

- Python 3
- FastAPI
- SQLAlchemy
- SQLite
- Pydantic
