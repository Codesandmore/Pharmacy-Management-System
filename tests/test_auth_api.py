import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session
from app.models import User, UserRole
from app.security import get_password_hash


class TestAuthentication:
    """Test authentication endpoints"""
    
    def test_health_check(self, client: TestClient):
        """Test basic health check endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Pharmacy PMS Lite API"
        assert data["version"] == "0.1.0"
    
    def test_inventory_health(self, client: TestClient):
        """Test inventory health check"""
        response = client.get("/inventory/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_login_without_user(self, client: TestClient):
        """Test login with non-existent user"""
        response = client.post(
            "/auth/login",
            data={"username": "nonexistent", "password": "wrongpass"}
        )
        assert response.status_code == 401
        assert "Incorrect username or password" in response.json()["detail"]
    
    def test_login_with_user(self, client: TestClient, session: Session):
        """Test login with valid user"""
        # Create test user
        user = User(
            username="testuser",
            password_hash=get_password_hash("testpass"),
            role=UserRole.USER,
            is_active=True
        )
        session.add(user)
        session.commit()
        
        # Login
        response = client.post(
            "/auth/login",
            data={"username": "testuser", "password": "testpass"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
    
    def test_protected_endpoint_without_auth(self, client: TestClient):
        """Test accessing protected endpoint without authentication"""
        response = client.get("/auth/me")
        assert response.status_code == 403
    
    def test_protected_endpoint_with_auth(self, client: TestClient, session: Session):
        """Test accessing protected endpoint with authentication"""
        # Create test user
        user = User(
            username="testuser",
            password_hash=get_password_hash("testpass"),
            role=UserRole.USER,
            is_active=True
        )
        session.add(user)
        session.commit()
        
        # Login to get token
        login_response = client.post(
            "/auth/login",
            data={"username": "testuser", "password": "testpass"}
        )
        token = login_response.json()["access_token"]
        
        # Access protected endpoint
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "testuser"
        assert data["role"] == "user"