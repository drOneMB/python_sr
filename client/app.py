"""Kivy application that captures sensor data and uploads it to the backend."""
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import requests
from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.properties import DictProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from plyer import accelerometer, camera, gps, gyroscope

API_URL = "http://127.0.0.1:8000/api/v1/readings"
IMAGE_DIR = Path.home() / "SensorRelay"
IMAGE_DIR.mkdir(exist_ok=True)

KV = """
<SensorLayout>:
    orientation: "vertical"
    padding: dp(16)
    spacing: dp(12)

    Label:
        text: root.status_text
        size_hint_y: None
        height: self.texture_size[1] + dp(10)

    Button:
        text: "Wykonaj zdjęcie i wyślij"
        size_hint_y: None
        height: dp(48)
        on_press: root.capture_and_send()

    Button:
        text: "Wyślij tylko dane z sensorów"
        size_hint_y: None
        height: dp(48)
        on_press: root.send_sensor_payload()
"""


class SensorLayout(BoxLayout):
    """Main widget orchestrating sensor sampling and data upload."""

    status_text = StringProperty("Oczekiwanie na dane...")
    latest_data = DictProperty({})

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.device_id = f"device-{App.get_running_app().user_id}"
        self._gps_started = False
        Clock.schedule_interval(self.update_sensor_data, 1)

    def update_sensor_data(self, *_args: Any) -> None:
        """Read available sensor data and update UI."""

        try:
            accelerometer.enable()
            accel_vals = accelerometer.acceleration or (None, None, None)
        except NotImplementedError:
            accel_vals = (None, None, None)

        try:
            gyroscope.enable()
            gyro_vals = gyroscope.rotation or (None, None, None)
        except NotImplementedError:
            gyro_vals = (None, None, None)

        if not self._gps_started:
            try:
                gps.configure(on_location=self._on_gps_location)
                gps.start(minTime=1000, minDistance=0)
                self._gps_started = True
            except NotImplementedError:
                self.latest_data.pop("location", None)

        self.latest_data.update(
            {
                "timestamp": datetime.utcnow().isoformat(),
                "accelerometer": {
                    "x": accel_vals[0],
                    "y": accel_vals[1],
                    "z": accel_vals[2],
                },
                "gyroscope": {
                    "x": gyro_vals[0],
                    "y": gyro_vals[1],
                    "z": gyro_vals[2],
                },
            }
        )
        self.status_text = (
            "Przyspieszenie: "
            f"x={accel_vals[0]:.2f} y={accel_vals[1]:.2f} z={accel_vals[2]:.2f}"
            if None not in accel_vals
            else "Przyspieszenie: niedostępne"
        )

    def _on_gps_location(self, **kwargs: Any) -> None:
        """Callback invoked when GPS sends an update."""

        self.latest_data["location"] = {
            "latitude": kwargs.get("lat"),
            "longitude": kwargs.get("lon"),
            "altitude": kwargs.get("altitude"),
        }

    def capture_and_send(self) -> None:
        """Capture an image using the device camera and send everything to the backend."""

        file_path = IMAGE_DIR / f"capture-{datetime.utcnow().timestamp()}.jpg"
        try:
            camera.take_picture(filename=str(file_path), on_complete=lambda _: self._send_payload(file_path))
        except NotImplementedError:
            self.status_text = "Kamera nie jest dostępna na tym urządzeniu"

    def send_sensor_payload(self) -> None:
        """Send the latest sensor payload without capturing an image."""

        self._send_payload()

    def _send_payload(self, image_path: Optional[Path] = None) -> None:
        """Serialize the payload and send it to the API."""

        payload = self._build_payload()
        files = None
        if image_path is not None and image_path.exists():
            files = {"image": (image_path.name, image_path.read_bytes(), "image/jpeg")}

        try:
            response = requests.post(API_URL, data=payload, files=files, timeout=10)
            response.raise_for_status()
            self.status_text = "Dane wysłane poprawnie"
        except requests.RequestException as exc:  # pragma: no cover - network interaction
            self.status_text = f"Błąd podczas wysyłania danych: {exc}"

    def _build_payload(self) -> Dict[str, Any]:
        """Convert the collected sensor information into a form payload."""

        timestamp = self.latest_data.get("timestamp", datetime.utcnow().isoformat())
        accelerometer_data = self.latest_data.get("accelerometer", {})
        gyroscope_data = self.latest_data.get("gyroscope", {})
        location = self.latest_data.get("location", {})
        return {
            "device_id": self.device_id,
            "timestamp": timestamp,
            "accelerometer_x": accelerometer_data.get("x"),
            "accelerometer_y": accelerometer_data.get("y"),
            "accelerometer_z": accelerometer_data.get("z"),
            "gyroscope_x": gyroscope_data.get("x"),
            "gyroscope_y": gyroscope_data.get("y"),
            "gyroscope_z": gyroscope_data.get("z"),
            "latitude": location.get("latitude"),
            "longitude": location.get("longitude"),
            "altitude": location.get("altitude"),
        }


class SensorRelayApp(App):
    """Kivy application entry point."""

    user_id = StringProperty()

    def build(self) -> SensorLayout:
        Builder.load_string(KV)
        self.user_id = self._generate_user_id()
        return SensorLayout()

    def _generate_user_id(self) -> str:
        settings_path = IMAGE_DIR / "settings.json"
        if settings_path.exists():
            return settings_path.read_text() or "anonymous"
        user_id = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        settings_path.write_text(user_id)
        return user_id


if __name__ == "__main__":
    SensorRelayApp().run()
