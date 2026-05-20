def test_api_login_success(client, init_database):
    """Doğru bilgilerle API girişi yapıldığında 200 dönmeli ve token vermeli."""
    response = client.post('/api/auth/login', json={
        "email": "test@example.com",
        "password": "password123"
    })
    
    assert response.status_code == 200
    data = response.get_json()
    assert "access_token" in data
    assert data["user"]["name"] == "Test User"

def test_api_login_failure(client, init_database):
    """Yanlış şifre ile giriş yapıldığında 401 Unauthorized hatası dönmeli."""
    response = client.post('/api/auth/login', json={
        "email": "test@example.com",
        "password": "wrongpassword"
    })
    assert response.status_code == 401