"""SQLite persistence layer for the weather diary."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Iterator

DB_PATH = os.getenv("WEATHER_DIARY_DB", "weather_diary.db")


def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db() -> None:
    with connect() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS locations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                latitude REAL NOT NULL CHECK(latitude BETWEEN -90 AND 90),
                longitude REAL NOT NULL CHECK(longitude BETWEEN -180 AND 180),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS observations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                location_id INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
                observed_at TEXT NOT NULL,
                temperature REAL NOT NULL,
                humidity INTEGER NOT NULL CHECK(humidity BETWEEN 0 AND 100),
                pressure REAL NOT NULL CHECK(pressure > 0),
                wind_speed REAL NOT NULL CHECK(wind_speed >= 0),
                description TEXT NOT NULL DEFAULT '',
                precipitation TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS idx_observations_location_time
                ON observations(location_id, observed_at);
            """
        )


def get_db() -> Iterator[sqlite3.Connection]:
    db = connect()
    try:
        yield db
    finally:
        db.close()
