"""Shared SQLAlchemy schema and connection for SQLite and Neon."""

import os
import sqlalchemy as db
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
url = os.getenv("DATABASE_URL", "sqlite:///history.db").replace(
    "postgresql://", "postgresql+psycopg://", 1
)
engine = db.create_engine(url, pool_pre_ping=True)
meta = db.MetaData()
notes = db.Table(
    "transcripts",
    meta,
    db.Column("id", db.String, primary_key=True),
    db.Column("owner", db.String, index=True),
    db.Column("title", db.String),
    db.Column("content", db.Text),
    db.Column("seconds", db.Integer),
    db.Column("created", db.String),
)
meta.create_all(engine)
