"""FastAPI application providing endpoints for sensor data ingestion and retrieval."""
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from uuid import uuid4

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .database import DATA_DIR, engine, get_session
from .models import Base, SensorReading
from .schemas import SensorReadingResponse

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Sensor Relay API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/v1/readings", response_model=SensorReadingResponse, status_code=201)
async def create_reading(
    device_id: str = Form(...),
    timestamp: datetime = Form(...),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    altitude: Optional[float] = Form(None),
    accelerometer_x: Optional[float] = Form(None),
    accelerometer_y: Optional[float] = Form(None),
    accelerometer_z: Optional[float] = Form(None),
    gyroscope_x: Optional[float] = Form(None),
    gyroscope_y: Optional[float] = Form(None),
    gyroscope_z: Optional[float] = Form(None),
    image: Optional[UploadFile] = File(None),
    session: Session = Depends(get_session),
):
    """Persist a new sensor reading and optional image."""

    image_path: Optional[str] = None
    if image is not None:
        extension = Path(image.filename).suffix or ".jpg"
        filename = f"{uuid4().hex}{extension}"
        file_path = DATA_DIR / filename
        file_path.write_bytes(await image.read())
        image_path = filename

    reading = SensorReading(
        device_id=device_id,
        timestamp=timestamp,
        latitude=latitude,
        longitude=longitude,
        altitude=altitude,
        accelerometer_x=accelerometer_x,
        accelerometer_y=accelerometer_y,
        accelerometer_z=accelerometer_z,
        gyroscope_x=gyroscope_x,
        gyroscope_y=gyroscope_y,
        gyroscope_z=gyroscope_z,
        image_path=image_path,
    )
    session.add(reading)
    session.commit()
    session.refresh(reading)
    return reading


@app.get("/api/v1/readings", response_model=List[SensorReadingResponse])
def list_readings(
    skip: int = 0,
    limit: int = 100,
    device_id: Optional[str] = None,
    session: Session = Depends(get_session),
):
    """Return stored readings, optionally filtered by device identifier."""

    query = session.query(SensorReading).order_by(SensorReading.timestamp.desc())
    if device_id:
        query = query.filter(SensorReading.device_id == device_id)
    readings = query.offset(skip).limit(min(limit, 500)).all()
    return readings


@app.get("/api/v1/readings/{reading_id}/image")
def get_reading_image(reading_id: int, session: Session = Depends(get_session)):
    """Serve the stored image associated with a reading."""

    reading = session.get(SensorReading, reading_id)
    if reading is None:
        raise HTTPException(status_code=404, detail="Reading not found")
    if reading.image_path is None:
        raise HTTPException(status_code=404, detail="Reading has no associated image")

    file_path = DATA_DIR / reading.image_path
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Stored image file is missing")
    return FileResponse(file_path)


@app.get("/health")
def healthcheck() -> dict[str, str]:
    """Simple healthcheck endpoint."""

    return {"status": "ok"}
