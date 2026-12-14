"""HTTP API for recording and browsing weather observations."""
from __future__ import annotations

import json
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException, Query, status
import sqlite3

from .database import get_db, init_db
from .schemas import LocationCreate, ObservationCreate, PRECIPITATION_TYPES

app = FastAPI(title="Weather Diary API", description="API для хранения погодных наблюдений", version="1.0.0")


@app.on_event("startup")
def startup() -> None:
    init_db()


def location_payload(row: sqlite3.Row) -> dict:
    return {"id": row["id"], "name": row["name"], "latitude": row["latitude"],
            "longitude": row["longitude"], "coordinates": (row["latitude"], row["longitude"]),
            "created_at": row["created_at"]}


def observation_payload(row: sqlite3.Row) -> dict:
    # Keep the weather properties as a dictionary and precipitations as a set
    # in the domain representation; JSON responses use arrays for the set.
    weather = {key: row[key] for key in ("temperature", "humidity", "pressure", "wind_speed", "description")}
    precipitation = set(json.loads(row["precipitation"]))
    return {"id": row["id"], "location_id": row["location_id"], "observed_at": row["observed_at"],
            "weather": weather, "precipitation": sorted(precipitation), "created_at": row["created_at"]}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/locations", status_code=status.HTTP_201_CREATED)
def create_location(payload: LocationCreate, db: sqlite3.Connection = Depends(get_db)) -> dict:
    cursor = db.execute("INSERT INTO locations(name, latitude, longitude) VALUES (?, ?, ?)",
                        (payload.name.strip(), payload.latitude, payload.longitude))
    row = db.execute("SELECT * FROM locations WHERE id = ?", (cursor.lastrowid,)).fetchone()
    db.commit()
    return location_payload(row)


@app.get("/locations")
def list_locations(db: sqlite3.Connection = Depends(get_db)) -> list[dict]:
    return [location_payload(row) for row in db.execute("SELECT * FROM locations ORDER BY name, id")]


@app.get("/locations/{location_id}")
def get_location(location_id: int, db: sqlite3.Connection = Depends(get_db)) -> dict:
    row = db.execute("SELECT * FROM locations WHERE id = ?", (location_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Location not found")
    return location_payload(row)


@app.delete("/locations/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_location(location_id: int, db: sqlite3.Connection = Depends(get_db)) -> None:
    cursor = db.execute("DELETE FROM locations WHERE id = ?", (location_id,))
    db.commit()
    if cursor.rowcount == 0:
        raise HTTPException(404, "Location not found")


@app.post("/observations", status_code=status.HTTP_201_CREATED)
def create_observation(payload: ObservationCreate, db: sqlite3.Connection = Depends(get_db)) -> dict:
    if db.execute("SELECT 1 FROM locations WHERE id = ?", (payload.location_id,)).fetchone() is None:
        raise HTTPException(404, "Location not found")
    weather = payload.weather.model_dump()
    cursor = db.execute(
        """INSERT INTO observations(location_id, observed_at, temperature, humidity, pressure,
           wind_speed, description, precipitation) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (payload.location_id, payload.observed_at.isoformat(), weather["temperature"], weather["humidity"],
         weather["pressure"], weather["wind_speed"], weather["description"],
         json.dumps(payload.precipitation)),
    )
    row = db.execute("SELECT * FROM observations WHERE id = ?", (cursor.lastrowid,)).fetchone()
    db.commit()
    return observation_payload(row)


@app.get("/observations")
def list_observations(
    location_id: int | None = Query(default=None, gt=0),
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    if from_date and to_date and from_date > to_date:
        raise HTTPException(422, "from_date must not be later than to_date")
    clauses: list[str] = []
    params: list[object] = []
    if location_id is not None:
        clauses.append("location_id = ?")
        params.append(location_id)
    if from_date is not None:
        clauses.append("observed_at >= ?")
        params.append(from_date.isoformat())
    if to_date is not None:
        clauses.append("observed_at <= ?")
        params.append(to_date.isoformat())
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    rows = db.execute(f"SELECT * FROM observations{where} ORDER BY observed_at DESC, id DESC LIMIT ? OFFSET ?",
                      (*params, limit, offset))
    return [observation_payload(row) for row in rows]


@app.get("/observations/{observation_id}")
def get_observation(observation_id: int, db: sqlite3.Connection = Depends(get_db)) -> dict:
    row = db.execute("SELECT * FROM observations WHERE id = ?", (observation_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Observation not found")
    return observation_payload(row)


@app.delete("/observations/{observation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_observation(observation_id: int, db: sqlite3.Connection = Depends(get_db)) -> None:
    cursor = db.execute("DELETE FROM observations WHERE id = ?", (observation_id,))
    db.commit()
    if cursor.rowcount == 0:
        raise HTTPException(404, "Observation not found")
