"""Validation schemas and domain constants."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

PRECIPITATION_TYPES = {"rain", "snow", "sleet", "hail", "none"}


class LocationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class Location(LocationCreate):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class WeatherParameters(BaseModel):
    temperature: float = Field(ge=-100, le=70)
    humidity: int = Field(ge=0, le=100)
    pressure: float = Field(gt=0, le=1200)
    wind_speed: float = Field(ge=0, le=150)
    description: str = Field(default="", max_length=500)


class ObservationCreate(BaseModel):
    location_id: int = Field(gt=0)
    observed_at: datetime
    weather: WeatherParameters
    precipitation: list[str] = Field(default_factory=lambda: ["none"])

    @field_validator("precipitation")
    @classmethod
    def validate_precipitation(cls, values: list[str]) -> list[str]:
        selected = set(values)
        invalid = selected - PRECIPITATION_TYPES
        if invalid:
            raise ValueError(f"Unknown precipitation types: {', '.join(sorted(invalid))}")
        if not selected:
            raise ValueError("At least one precipitation type is required")
        if "none" in selected and len(selected) > 1:
            raise ValueError("'none' cannot be combined with other precipitation types")
        return sorted(selected)


class Observation(BaseModel):
    id: int
    location_id: int
    observed_at: datetime
    weather: WeatherParameters
    precipitation: list[str]
    created_at: datetime
