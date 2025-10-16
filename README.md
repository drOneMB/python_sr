# Sensor Relay Platform

A reference implementation of a system for capturing sensor and camera data on a mobile device and uploading it to a Python backend for storage and later analysis. The repository contains:

- `client/` – a Kivy-based mobile client that uses Plyer to capture accelerometer, gyroscope, GPS and camera data and uploads it to the backend.
- `server/` – a FastAPI backend that persists incoming sensor readings (and optional photos) in a SQLite database and exposes endpoints to retrieve them.

## Backend (FastAPI)

### Installation

```bash
cd server
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Running the API locally

```bash
uvicorn server.main:app --reload
```

The API will be available under `http://127.0.0.1:8000`. Use the interactive documentation at `/docs` to inspect the endpoints.

## Mobile client (Kivy)

The client application is meant to be packaged for Android (using Buildozer) or for desktop testing.

### Installation for desktop testing

```bash
cd client
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> **Note:** Access to hardware sensors depends on your platform. When running on desktop, some sensors may not be available and the app will gracefully degrade.

### Running the client

```bash
python app.py
```

The main screen allows you to either send only the currently captured sensor data or to capture a photo, which will be uploaded together with the sensor payload.

Before sending, make sure the backend is running and reachable at the URL defined in `API_URL` inside `client/app.py`.

## Data model

Each reading stored by the backend contains:

- Device identifier and timestamp supplied by the client.
- Optional location information (latitude, longitude, altitude).
- Accelerometer and gyroscope values for all three axes.
- A reference to the photo captured by the client (if provided). Images are stored on disk inside `server/storage/`.

## Extending the solution

- **Authentication** – add an authentication layer (e.g. JWT tokens) to validate device requests.
- **Additional sensors** – integrate more device sensors exposed by Plyer (e.g. magnetometer, proximity) and extend the backend schema accordingly.
- **Analytics** – create additional endpoints or scheduled jobs that process the collected data for dashboards or alerts.
