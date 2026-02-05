# database.py - ПРОВЕРЕННАЯ РАБОЧАЯ ВЕРСИЯ
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# База данных SQLite
DATABASE_URL = "sqlite:///./support_chat.db"

# Создаем движок базы данных
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Создаем фабрику сессий
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для моделей
Base = declarative_base()

# Функция для получения подключения к БД
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()