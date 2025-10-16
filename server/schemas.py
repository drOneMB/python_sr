"""Pydantic schemas for request/response models."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class SensorReadingCreate(BaseModel):
    """Payload with sensor data sent by the mobile device."""

    device_id: str = Field(..., description="Unique identifier of the device")
    timestamp: datetime = Field(..., description="Timestamp when the data was captured")
    latitude: Optional[float] = Field(None, description="Latitude in decimal degrees")
    longitude: Optional[float] = Field(None, description="Longitude in decimal degrees")
    altitude: Optional[float] = Field(None, description="Altitude in meters")
    accelerometer_x: Optional[float] = None
    accelerometer_y: Optional[float] = None
    accelerometer_z: Optional[float] = None
    gyroscope_x: Optional[float] = None
    gyroscope_y: Optional[float] = None
    gyroscope_z: Optional[float] = None


class SensorReadingResponse(BaseModel):
    """Response returned by the API when reading data."""

    id: int
    device_id: str
    timestamp: datetime
    latitude: Optional[float]
    longitude: Optional[float]
    altitude: Optional[float]
    accelerometer_x: Optional[float]
    accelerometer_y: Optional[float]
    accelerometer_z: Optional[float]
    gyroscope_x: Optional[float]
    gyroscope_y: Optional[float]
    gyroscope_z: Optional[float]
    image_path: Optional[str]

    class Config:
        orm_mode = True
