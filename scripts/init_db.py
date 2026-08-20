import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.db.database import engine
from backend.db.models import Base

def init_db():
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully.")

if __name__ == "__main__":
    init_db()