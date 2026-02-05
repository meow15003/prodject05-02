import pytest
from httpx import AsyncClient
from main import app
from database import engine
from models import Base
import asyncio

@pytest.fixture(scope="function")
async def async_client():
    # Создаем тестовую базу данных
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client

@pytest.mark.asyncio
async def test_register_and_login(async_client):
    # Тест регистрации
    response = await async_client.post("/auth/register", json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "testuser"
    assert data["email"] == "test@example.com"
    
    # Тест логина
    response = await async_client.post("/auth/login", json={
        "username": "testuser",
        "password": "testpass123"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    return data["access_token"]

@pytest.mark.asyncio
async def test_create_session_and_message(async_client):
    # Получаем токен
    token = await test_register_and_login(async_client)
    headers = {"Authorization": f"Bearer {token}"}
    
    # Создаем сессию
    response = await async_client.post("/chat/session", headers=headers)
    assert response.status_code == 200
    session = response.json()
    session_id = session["id"]
    
    # Отправляем сообщение
    response = await async_client.post("/chat/message", 
        headers=headers,
        json={"text": "Привет", "session_id": session_id}
    )
    assert response.status_code == 200
    message = response.json()
    assert message["sender"] == "bot"
    assert len(message["text"]) > 0
    
    # Получаем историю
    response = await async_client.get(f"/chat/history/{session_id}", headers=headers)
    assert response.status_code == 200
    history = response.json()
    assert len(history) == 2  # Сообщение пользователя и ответ бота
    assert history[0]["sender"] == "user"
    assert history[1]["sender"] == "bot"

@pytest.mark.asyncio
async def test_invalid_message(async_client):
    token = await test_register_and_login(async_client)
    headers = {"Authorization": f"Bearer {token}"}
    
    # Пустое сообщение
    response = await async_client.post("/chat/message", 
        headers=headers,
        json={"text": "   "}
    )
    assert response.status_code == 422  # Ошибка валидации