import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

class DatabaseSingleton:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabaseSingleton, cls).__new__(cls)
            # Inizializza la connessione solo la prima volta
            db_url = os.getenv("DATABASE_URL", "postgresql://llmuser:llmpassword@chat-db:5432/chat_history")
            cls._instance.engine = create_engine(db_url, pool_size=10, max_overflow=20)
            cls._instance.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=cls._instance.engine)
            cls._instance.Base = declarative_base()
        return cls._instance

# Istanza globale
db_manager = DatabaseSingleton()
Base = db_manager.Base

# Dependency Injection per FastAPI
def get_db():
    db = db_manager.SessionLocal()
    try:
        yield db
    finally:
        db.close()