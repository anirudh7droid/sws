import os
import logging
from datetime import datetime, timedelta
from flask import Flask, jsonify, request, send_from_directory
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, Device, Reading, Alert
from mqtt_handler import start_mqtt_client
from analytics import get_device_stats, get_all_device_summary, detect_anomalies

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///iot.db")
MQTT_BROKER = os.environ.get("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", 1883))

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine)


def get_session():
    return SessionLocal()


@app.route("/")
def index():
    return send_from_directory("/app/dashboard", "index.html")


@app.route("/api/devices", methods=["GET"])
def list_devices():
    session = get_session()
    try:
        devices = session.query(Device).all()
        return jsonify([d.to_dict() for d in devices])
    finally:
        session.close()


@app.route("/api/devices/<device_id>", methods=["GET"])
def get_device(device_id):
    session = get_session()
    try:
        device = session.query(Device).filter_by(id=device_id).first()
        if not device:
            return jsonify({"error": "Device not found"}), 404
        return jsonify(device.to_dict())
    finally:
        session.close()


@app.route("/api/devices", methods=["POST"])
def register_device():
    data = request.get_json()
    if not data or not all(k in data for k in ["id", "sensor_type", "location"]):
        return jsonify({"error": "Missing required fields: id, sensor_type, location"}), 400

    session = get_session()
    try:
        existing = session.query(Device).filter_by(id=data["id"]).first()
        if existing:
            return jsonify({"error": "Device already registered"}), 409

        device = Device(
            id=data["id"],
            sensor_type=data["sensor_type"],
            location=data["location"],
            status="registered",
        )
        session.add(device)
        session.commit()
        return jsonify(device.to_dict()), 201
    finally:
        session.close()


@app.route("/api/devices/<device_id>/control", methods=["POST"])
def control_device(device_id):
    data = request.get_json()
    action = data.get("action") if data else None

    if action not in ("activate", "deactivate", "reset"):
        return jsonify({"error": "Invalid action. Use: activate, deactivate, reset"}), 400

    session = get_session()
    try:
        device = session.query(Device).filter_by(id=device_id).first()
        if not device:
            return jsonify({"error": "Device not found"}), 404

        status_map = {"activate": "online", "deactivate": "offline", "reset": "online"}
        device.status = status_map[action]
        if action == "reset":
            device.total_readings = 0

        session.commit()
        return jsonify({"device_id": device_id, "action": action, "new_status": device.status})
    finally:
        session.close()


@app.route("/api/devices/<device_id>/readings", methods=["GET"])
def get_readings(device_id):
    hours = int(request.args.get("hours", 24))
    limit = int(request.args.get("limit", 100))

    session = get_session()
    try:
        since = datetime.utcnow() - timedelta(hours=hours)
        readings = (
            session.query(Reading)
            .filter(Reading.device_id == device_id, Reading.timestamp >= since)
            .order_by(Reading.timestamp.desc())
            .limit(limit)
            .all()
        )
        return jsonify([r.to_dict() for r in readings])
    finally:
        session.close()


@app.route("/api/readings/latest", methods=["GET"])
def latest_readings():
    session = get_session()
    try:
        devices = session.query(Device).all()
        result = {}
        for device in devices:
            latest = (
                session.query(Reading)
                .filter_by(device_id=device.id)
                .order_by(Reading.timestamp.desc())
                .first()
            )
            result[device.id] = {
                "device": device.to_dict(),
                "reading": latest.to_dict() if latest else None,
            }
        return jsonify(result)
    finally:
        session.close()


@app.route("/api/analytics", methods=["GET"])
def analytics_overview():
    session = get_session()
    try:
        summary = get_all_device_summary(session)
        return jsonify(summary)
    finally:
        session.close()


@app.route("/api/analytics/<device_id>", methods=["GET"])
def device_analytics(device_id):
    hours = int(request.args.get("hours", 24))
    session = get_session()
    try:
        stats = get_device_stats(session, device_id, hours)
        anomalies = detect_anomalies(session, device_id)
        return jsonify({"stats": stats, "anomalies": anomalies})
    finally:
        session.close()


@app.route("/api/alerts", methods=["GET"])
def get_alerts():
    resolved = request.args.get("resolved", "false").lower() == "true"
    limit = int(request.args.get("limit", 50))

    session = get_session()
    try:
        alerts = (
            session.query(Alert)
            .filter_by(resolved=resolved)
            .order_by(Alert.created_at.desc())
            .limit(limit)
            .all()
        )
        return jsonify([a.to_dict() for a in alerts])
    finally:
        session.close()


@app.route("/api/alerts/<int:alert_id>/resolve", methods=["POST"])
def resolve_alert(alert_id):
    session = get_session()
    try:
        alert = session.query(Alert).filter_by(id=alert_id).first()
        if not alert:
            return jsonify({"error": "Alert not found"}), 404
        alert.resolved = True
        session.commit()
        return jsonify({"alert_id": alert_id, "resolved": True})
    finally:
        session.close()


@app.route("/api/status", methods=["GET"])
def system_status():
    session = get_session()
    try:
        total_devices = session.query(Device).count()
        online_devices = session.query(Device).filter_by(status="online").count()
        total_readings = session.query(Reading).count()
        active_alerts = session.query(Alert).filter_by(resolved=False).count()
        return jsonify({
            "total_devices": total_devices,
            "online_devices": online_devices,
            "total_readings": total_readings,
            "active_alerts": active_alerts,
            "uptime": datetime.utcnow().isoformat(),
        })
    finally:
        session.close()


if __name__ == "__main__":
    logger.info("Starting IoT Backend...")
    start_mqtt_client(MQTT_BROKER, MQTT_PORT, SessionLocal)
    app.run(host="0.0.0.0", port=5000, debug=False)
