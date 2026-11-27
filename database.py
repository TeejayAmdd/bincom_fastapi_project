import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv()

host = os.getenv("DB_HOST", "127.0.0.1")
port = os.getenv("DB_PORT", "3306")
name = os.getenv("DB_NAME", "bincomphptest")
user = os.getenv("DB_USER", "root")
password = os.getenv("DB_PASSWORD", "")

# URL-encode credentials if your password contains special characters.
DATABASE_URL = (
    f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}?charset=utf8mb4"
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
