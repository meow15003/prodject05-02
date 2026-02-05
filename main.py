# main.py - УПРОЩЕННАЯ РАБОЧАЯ ВЕРСИЯ
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.sql import func
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
import uvicorn

# ===== НАСТРОЙКИ =====
SECRET_KEY = "test-secret-key-123456"
ALGORITHM = "HS256"

# ===== БАЗА ДАННЫХ =====
# Вместо импорта из database.py - создаем здесь
DATABASE_URL = "sqlite:///./support_chat.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ===== МОДЕЛИ БАЗЫ ДАННЫХ =====
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(100))
    hashed_password = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class ChatSession(Base):
    __tablename__ = "sessions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"))
    text = Column(Text)
    sender = Column(String(20))  # "user" или "bot"
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# Создаем таблицы в базе данных
Base.metadata.create_all(bind=engine)

# ===== СОЗДАЕМ ПРИЛОЖЕНИЕ =====
app = FastAPI(title="Support Chatbot API")

# ===== ПОМОЩНИКИ =====
def get_db():
    """Получаем подключение к базе данных"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password):
    """Хешируем пароль"""
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    """Проверяем пароль"""
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(username):
    """Создаем JWT токен"""
    expire = datetime.utcnow() + timedelta(minutes=30)
    to_encode = {"sub": username, "exp": expire}
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_bot_response(user_message):
    """Логика бота"""
    message_lower = user_message.lower()
    
    if "привет" in message_lower:
        return "Привет! Я бот технической поддержки. Чем могу помочь?"
    elif "помощь" in message_lower:
        return "Я могу помочь с техническими вопросами. Опишите вашу проблему."
    elif "ошибка" in message_lower:
        return "Опишите ошибку подробнее. Что вы делали, когда она появилась?"
    elif "спасибо" in message_lower:
        return "Пожалуйста! Обращайтесь, если нужна помощь."
    else:
        return "Извините, не совсем понял. Можете переформулировать вопрос?"

# ===== API ЭНДПОИНТЫ =====

@app.get("/")
def root():
    """Главная страница"""
    return {
        "message": "Support Chatbot API",
        "docs": "/docs",
        "version": "1.0.0"
    }

@app.post("/auth/register")
def register_user(username: str, password: str, db: Session = Depends(get_db)):
    """Регистрация нового пользователя"""
    # Проверяем, есть ли такой пользователь
    existing_user = db.query(User).filter(User.username == username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    # Создаем нового пользователя
    new_user = User(
        username=username,
        email=f"{username}@example.com",  # простая генерация email
        hashed_password=hash_password(password)
    )
    
    db.add(new_user)
    db.commit()
    
    return {
        "message": "User created successfully",
        "user_id": new_user.id,
        "username": new_user.username
    }

@app.post("/auth/login")
def login_user(username: str, password: str, db: Session = Depends(get_db)):
    """Авторизация пользователя"""
    # Ищем пользователя
    user = db.query(User).filter(User.username == username).first()
    
    # Проверяем пароль
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    # Создаем токен
    access_token = create_access_token(username)
    
    return {
        "access_token": access_token,
        "token_type": "bearer"
    }

@app.post("/chat/message")
def send_message_to_bot(message: str, db: Session = Depends(get_db)):
    """Отправить сообщение боту"""
    # Создаем новую сессию чата
    new_session = ChatSession()
    db.add(new_session)
    db.commit()
    
    # Сохраняем сообщение пользователя
    user_message = Message(
        session_id=new_session.id,
        text=message,
        sender="user"
    )
    db.add(user_message)
    
    # Получаем ответ бота
    bot_response = get_bot_response(message)
    
    # Сохраняем ответ бота
    bot_message = Message(
        session_id=new_session.id,
        text=bot_response,
        sender="bot"
    )
    db.add(bot_message)
    
    db.commit()
    
    return {
        "session_id": new_session.id,
        "user_message": message,
        "bot_response": bot_response
    }

@app.get("/chat/history/{session_id}")
def get_chat_history(session_id: int, db: Session = Depends(get_db)):
    """Получить историю чата"""
    # Получаем все сообщения для этой сессии
    messages = db.query(Message)\
        .filter(Message.session_id == session_id)\
        .order_by(Message.created_at.asc())\
        .all()
    
    # Формируем ответ
    history = []
    for msg in messages:
        history.append({
            "id": msg.id,
            "text": msg.text,
            "sender": msg.sender,
            "created_at": msg.created_at.isoformat() if msg.created_at else None
        })
    
    return history

# ===== ЗАПУСК СЕРВЕРА =====
if __name__ == "__main__":
    print("=" * 50)
    print("🚀 ЗАПУСКАЕМ CHATBOT API")
    print("=" * 50)
    print("📖 Документация: http://localhost:8000/docs")
    print("🏠 Главная страница: http://localhost:8000")
    print("=" * 50)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )