from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy_utils import create_database, database_exists

DATABASE_URL = "mysql+pymysql://root:123456@localhost:3306/ss18_baitap5_db"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    bind=engine
)

def get_db():
    db = SessionLocal()
    try:
        with db.begin():
            yield db
    finally:
        db.close()

if not database_exists(DATABASE_URL):
    create_database(DATABASE_URL)
