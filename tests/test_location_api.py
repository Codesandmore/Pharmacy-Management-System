import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session
from app.models import User, UserRole
from app.security import get_password_hash


class TestLocationAPI:
    """Test location encoding API endpoints"""
    
    def setup_auth_user(self, session: Session, client: TestClient):
        """Helper to create user and get auth token"""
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
        return login_response.json()["access_token"]
    
    def test_encode_location(self, client: TestClient, session: Session):
        """Test location encoding endpoint"""
        token = self.setup_auth_user(session, client)
        
        response = client.post(
            "/locations/encode",
            json={"cabinet": 1, "drawer": 2, "box": 3},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["location_code"] == "C01-D02-B03"
    
    def test_decode_location(self, client: TestClient, session: Session):
        """Test location decoding endpoint"""
        token = self.setup_auth_user(session, client)
        
        response = client.post(
            "/locations/decode",
            json={"location_code": "C01-D02-B03"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["cabinet"] == 1
        assert data["drawer"] == 2
        assert data["box"] == 3
    
    def test_validate_location_valid(self, client: TestClient, session: Session):
        """Test location validation with valid code"""
        token = self.setup_auth_user(session, client)
        
        response = client.post(
            "/locations/validate",
            json={"location_code": "C01-D02-B03"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_valid"] is True
        assert data["error_message"] is None
    
    def test_validate_location_invalid(self, client: TestClient, session: Session):
        """Test location validation with invalid code"""
        token = self.setup_auth_user(session, client)
        
        response = client.post(
            "/locations/validate",
            json={"location_code": "INVALID"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_valid"] is False
        assert data["error_message"] is not None
    
    def test_encode_invalid_values(self, client: TestClient, session: Session):
        """Test encoding with invalid values"""
        token = self.setup_auth_user(session, client)
        
        response = client.post(
            "/locations/encode",
            json={"cabinet": 0, "drawer": 1, "box": 1},  # Invalid cabinet
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 400
    
    def test_decode_invalid_format(self, client: TestClient, session: Session):
        """Test decoding with invalid format"""
        token = self.setup_auth_user(session, client)
        
        response = client.post(
            "/locations/decode",
            json={"location_code": "INVALID-FORMAT"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 400