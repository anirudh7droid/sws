import json
import threading
import logging
from datetime import datetime
import paho.mqtt.client as mqtt
from sqlalchemy.orm import Session
from models import Device, Reading, Alert
from alerts import check_thresholds

logger = logging.getLogger(__name__)

TOPIC = "iot/devices/#"


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        client.subscribe(TOPIC)
        logger.info("MQTT connected and subscribed to %s", TOPIC)
    else:
        logger.error("MQTT connection failed with code %d", rc)


def on_message(client, userdata, msg):
    session_factory = userdata["session_factory"]
    session: Session = session_factory()

    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        device_id = payload["device_id"]
        sensor_type = payload["sensor_type"]
        location = payload["location"]
        value = float(payload["value"])
        timestamp = datetime.fromisoformat(payload["timestamp"].replace("Z", "+00:00"))
        timestamp = timestamp.replace(tzinfo=None)

        device = session.query(Device).filter_by(id=device_id).first()
        if not device:
            device = Device(
                id=device_id,
                sensor_type=sensor_type,
                location=location,
                status="online",
            )
            session.add(device)

        device.last_seen = datetime.utcnow()
        device.status = "online"
        device.total_readings = (device.total_readings or 0) + 1

        reading = Reading(
            device_id=device_id,
            sensor_type=sensor_type,
            location=location,
            value=value,
            timestamp=timestamp,
        )
        session.add(reading)

        alert_data = check_thresholds(device_id, sensor_type, value)
        if alert_data:
            alert = Alert(
                device_id=device_id,
                sensor_type=sensor_type,
                value=value,
                message=alert_data["message"],
                severity=alert_data["severity"],
            )
            session.add(alert)
            logger.warning("ALERT: %s", alert_data["message"])

        session.commit()

    except Exception as e:
        logger.exception("Error processing MQTT message: %s", e)
        session.rollback()
    finally:
        session.close()


def on_disconnect(client, userdata, rc):
    if rc != 0:
        logger.warning("MQTT disconnected unexpectedly. Code: %d", rc)


def start_mqtt_client(broker: str, port: int, session_factory):
    client = mqtt.Client(userdata={"session_factory": session_factory})
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect

    def run():
        try:
            client.connect(broker, port, keepalive=60)
            client.loop_forever()
        except Exception as e:
            logger.exception("MQTT client error: %s", e)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    logger.info("MQTT client thread started, connecting to %s:%d", broker, port)

    return client
