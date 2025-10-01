"""Tests for session API endpoints."""

import pytest
from fastapi import status


class TestSessionAPI:
    """Test session API endpoints."""
    
    def test_create_session(self, client, sample_session_data):
        """Test creating a new session."""
        response = client.post("/api/sessions/", json=sample_session_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert "id" in data
        assert data["scenario"] == sample_session_data["scenario"]
        assert data["status"] == "created"
    
    def test_get_presigned_upload_url(self, client, sample_session_data):
        """Test getting presigned upload URL."""
        # First create a session
        create_response = client.post("/api/sessions/", json=sample_session_data)
        session_id = create_response.json()["id"]
        
        # Get presigned URL
        response = client.post(f"/api/sessions/{session_id}/presign")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "upload_url" in data
        assert data["method"] == "PUT"
        assert "headers" in data
    
    def test_complete_upload(self, client, sample_session_data, sample_audio_url):
        """Test completing upload and starting processing."""
        # Create session
        create_response = client.post("/api/sessions/", json=sample_session_data)
        session_id = create_response.json()["id"]
        
        # Complete upload
        completion_data = {
            "audio_url": sample_audio_url,
            "duration_seconds": 120.0
        }
        response = client.post(f"/api/sessions/{session_id}/complete", json=completion_data)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "processing"
        assert data["stage"] == "stt"
        assert data["progress"] == 0
    
    def test_get_session_status(self, client, sample_session_data):
        """Test getting session status."""
        # Create session
        create_response = client.post("/api/sessions/", json=sample_session_data)
        session_id = create_response.json()["id"]
        
        # Get status
        response = client.get(f"/api/sessions/{session_id}/status")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "status" in data
        assert data["status"] == "created"
    
    def test_get_session(self, client, sample_session_data):
        """Test getting session details."""
        # Create session
        create_response = client.post("/api/sessions/", json=sample_session_data)
        session_id = create_response.json()["id"]
        
        # Get session
        response = client.get(f"/api/sessions/{session_id}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == session_id
        assert data["scenario"] == sample_session_data["scenario"]
    
    def test_list_sessions(self, client, sample_session_data):
        """Test listing sessions."""
        # Create a session
        client.post("/api/sessions/", json=sample_session_data)
        
        # List sessions
        response = client.get("/api/sessions/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "sessions" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data
        assert len(data["sessions"]) >= 1
    
    def test_get_nonexistent_session(self, client):
        """Test getting a session that doesn't exist."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        response = client.get(f"/api/sessions/{fake_id}")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
