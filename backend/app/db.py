# app/db.py

"""
This file handles database setup.

It creates:
1. the database engine, which is the connection layer to PostgreSQL
2. a function to create tables
3. a function to give us a database session inside each API request
"""

import os
from typing import Generator

from dotenv import load_dotenv
from sqlmodel import Session, SQLModel, create_engine
from app.models import UserProfile, ResumeBase
# Load variables from the .env file into the environment
load_dotenv()

# Read the database connection string from the environment
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is not set. Check your .env file.")

# Create the SQLAlchemy/SQLModel engine.
# echo=True prints SQL queries in the terminal, which is helpful while learning.
engine = create_engine(DATABASE_URL, echo=True)


def create_db_and_tables() -> None:
    """
    Create all tables defined by SQLModel models.

    This is useful for early development.
    Later, in a more advanced version, we would use migrations.
    """
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    """
    Provide a database session for each request.

    FastAPI will call this function when an endpoint asks for a session.
    The 'with' block makes sure the session closes properly afterward.
    """
    with Session(engine) as session:
        yield session
        
