"""
Test suite untuk FastAPI Items CRUD Microservice.

Mencakup:
1. CRUD Operations (Create, Read, Update, Delete)
2. Alur Autentikasi (Register & Login)
3. Pengujian RBAC (Access Denied untuk non-admin)
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base, get_db
from main import app

# ---------------------------------------------------------------------------
# Setup: In-memory SQLite database untuk testing
# ---------------------------------------------------------------------------
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_database():
    """Buat tabel sebelum setiap test dan hapus setelahnya."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


# ---------------------------------------------------------------------------
# Helper: Register dan login untuk mendapatkan auth header
# ---------------------------------------------------------------------------
def register_user(username: str = "testuser", password: str = "testpass123"):
    """Registrasi user biasa."""
    return client.post("/auth/register", json={"username": username, "password": password})


def register_admin(username: str = "adminuser", password: str = "adminpass123"):
    """Registrasi user lalu ubah role-nya menjadi admin secara langsung di DB."""
    client.post("/auth/register", json={"username": username, "password": password})
    # Update role di database
    db = TestingSessionLocal()
    from models import User

    user = db.query(User).filter(User.username == username).first()
    user.role = "admin"
    db.commit()
    db.close()


def login_user(username: str, password: str) -> str:
    """Login dan kembalikan token akses."""
    response = client.post("/auth/login", json={"username": username, "password": password})
    return response.json()["access_token"]


def auth_header(token: str) -> dict:
    """Buat header Authorization Bearer."""
    return {"Authorization": f"Bearer {token}"}


# ===========================================================================
# 1. PENGUJIAN ALUR AUTENTIKASI (Register / Login)
# ===========================================================================

class TestAuth:
    """Test case untuk alur autentikasi."""

    def test_register_user(self):
        """Test registrasi user baru berhasil → 201."""
        response = register_user()
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == "testuser"
        assert data["role"] == "user"
        assert "id" in data

    def test_register_duplicate_username(self):
        """Test registrasi dengan username yang sudah ada → 400."""
        register_user()
        response = register_user()  # Daftar lagi dengan username sama
        assert response.status_code == 400
        assert "sudah terdaftar" in response.json()["detail"]

    def test_login_success(self):
        """Test login dengan kredensial yang benar → 200 + token."""
        register_user()
        response = client.post(
            "/auth/login",
            json={"username": "testuser", "password": "testpass123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self):
        """Test login dengan password salah → 401."""
        register_user()
        response = client.post(
            "/auth/login",
            json={"username": "testuser", "password": "wrongpassword"},
        )
        assert response.status_code == 401
        assert "salah" in response.json()["detail"]


# ===========================================================================
# 2. PENGUJIAN CRUD OPERASIONAL
# ===========================================================================

class TestCRUD:
    """Test case untuk endpoint CRUD items."""

    def _setup_admin(self) -> str:
        """Buat admin dan kembalikan token-nya."""
        register_admin()
        return login_user("adminuser", "adminpass123")

    def test_create_item(self):
        """Test membuat item baru oleh admin → 201."""
        token = self._setup_admin()
        response = client.post(
            "/items/",
            json={"name": "SSD", "description": "SSD NVMe 1TB", "price": 1_500_000},
            headers=auth_header(token),
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "SSD"
        assert data["price"] == 1_500_000
        assert "id" in data

    def test_get_all_items(self):
        """Test mengambil semua items → 200 + list."""
        token = self._setup_admin()
        # Buat beberapa item dulu
        client.post(
            "/items/",
            json={"name": "Item A", "description": "Desc A", "price": 100},
            headers=auth_header(token),
        )
        client.post(
            "/items/",
            json={"name": "Item B", "description": "Desc B", "price": 200},
            headers=auth_header(token),
        )

        response = client.get("/items/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 2

    def test_get_item_by_id(self):
        """Test mengambil item berdasarkan ID → 200."""
        token = self._setup_admin()
        create_resp = client.post(
            "/items/",
            json={"name": "Keyboard", "description": "Mekanikal", "price": 800_000},
            headers=auth_header(token),
        )
        item_id = create_resp.json()["id"]

        response = client.get(f"/items/{item_id}")
        assert response.status_code == 200
        assert response.json()["name"] == "Keyboard"

    def test_get_item_not_found(self):
        """Test mengambil item yang tidak ada → 404."""
        response = client.get("/items/999")
        assert response.status_code == 404
        assert "tidak ditemukan" in response.json()["detail"]

    def test_update_item(self):
        """Test mengupdate item oleh admin → 200."""
        token = self._setup_admin()
        create_resp = client.post(
            "/items/",
            json={"name": "Mouse", "description": "Wireless", "price": 300_000},
            headers=auth_header(token),
        )
        item_id = create_resp.json()["id"]

        response = client.put(
            f"/items/{item_id}",
            json={"name": "Mouse Pro", "description": "Wireless Ergonomis", "price": 450_000},
            headers=auth_header(token),
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Mouse Pro"
        assert data["price"] == 450_000

    def test_delete_item(self):
        """Test menghapus item oleh admin → 200."""
        token = self._setup_admin()
        create_resp = client.post(
            "/items/",
            json={"name": "Headset", "description": "Gaming", "price": 500_000},
            headers=auth_header(token),
        )
        item_id = create_resp.json()["id"]

        response = client.delete(f"/items/{item_id}", headers=auth_header(token))
        assert response.status_code == 200
        assert "berhasil dihapus" in response.json()["detail"]

        # Pastikan item sudah terhapus
        get_resp = client.get(f"/items/{item_id}")
        assert get_resp.status_code == 404


# ===========================================================================
# 3. PENGUJIAN RBAC (Access Denied)
# ===========================================================================

class TestRBAC:
    """Test case untuk Role-Based Access Control."""

    def _setup_user_token(self) -> str:
        """Buat user biasa (role='user') dan kembalikan token-nya."""
        register_user(username="regularuser", password="userpass123")
        return login_user("regularuser", "userpass123")

    def test_create_item_no_auth(self):
        """Test membuat item tanpa token → 401 Unauthorized."""
        response = client.post(
            "/items/",
            json={"name": "Test", "description": "No auth", "price": 100},
        )
        assert response.status_code == 401

    def test_create_item_user_role(self):
        """Test membuat item dengan role 'user' → 403 Forbidden."""
        token = self._setup_user_token()
        response = client.post(
            "/items/",
            json={"name": "Test", "description": "User role", "price": 100},
            headers=auth_header(token),
        )
        assert response.status_code == 403
        assert "admin" in response.json()["detail"].lower()

    def test_update_item_user_role(self):
        """Test mengupdate item dengan role 'user' → 403 Forbidden."""
        token = self._setup_user_token()
        response = client.put(
            "/items/1",
            json={"name": "Hacked", "description": "Hacked", "price": 0},
            headers=auth_header(token),
        )
        assert response.status_code == 403

    def test_delete_item_user_role(self):
        """Test menghapus item dengan role 'user' → 403 Forbidden."""
        token = self._setup_user_token()
        response = client.delete("/items/1", headers=auth_header(token))
        assert response.status_code == 403
