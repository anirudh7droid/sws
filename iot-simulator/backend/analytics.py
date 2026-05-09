import pandas as pd
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from models import Reading


def get_device_stats(session: Session, device_id: str, hours: int = 24):
    since = datetime.utcnow() - timedelta(hours=hours)
    rows = (
        session.query(Reading)
        .filter(Reading.device_id == device_id, Reading.timestamp >= since)
        .order_by(Reading.timestamp.asc())
        .all()
    )

    if not rows:
        return {}

    df = pd.DataFrame([r.to_dict() for r in rows])
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["value"] = pd.to_numeric(df["value"])

    stats = {
        "device_id": device_id,
        "count": int(df["value"].count()),
        "mean": round(float(df["value"].mean()), 3),
        "min": round(float(df["value"].min()), 3),
        "max": round(float(df["value"].max()), 3),
        "std": round(float(df["value"].std()), 3),
        "latest": round(float(df["value"].iloc[-1]), 3),
        "trend": _compute_trend(df),
        "hourly_avg": _hourly_averages(df),
    }
    return stats


def _compute_trend(df: pd.DataFrame) -> str:
    if len(df) < 2:
        return "stable"
    first_half = df["value"].iloc[: len(df) // 2].mean()
    second_half = df["value"].iloc[len(df) // 2 :].mean()
    delta = second_half - first_half
    if delta > 2:
        return "rising"
    if delta < -2:
        return "falling"
    return "stable"


def _hourly_averages(df: pd.DataFrame):
    df = df.copy()
    df["hour"] = df["timestamp"].dt.floor("H")
    grouped = df.groupby("hour")["value"].mean().reset_index()
    return [
        {"hour": row["hour"].isoformat(), "avg": round(float(row["value"]), 3)}
        for _, row in grouped.iterrows()
    ]


def get_all_device_summary(session: Session):
    rows = session.query(Reading).all()
    if not rows:
        return []

    df = pd.DataFrame([r.to_dict() for r in rows])
    df["value"] = pd.to_numeric(df["value"])

    summary = (
        df.groupby(["device_id", "sensor_type"])["value"]
        .agg(["mean", "min", "max", "count", "last"])
        .reset_index()
    )

    return [
        {
            "device_id": row["device_id"],
            "sensor_type": row["sensor_type"],
            "mean": round(float(row["mean"]), 3),
            "min": round(float(row["min"]), 3),
            "max": round(float(row["max"]), 3),
            "count": int(row["count"]),
            "latest": round(float(row["last"]), 3),
        }
        for _, row in summary.iterrows()
    ]


def detect_anomalies(session: Session, device_id: str, hours: int = 1):
    since = datetime.utcnow() - timedelta(hours=hours)
    rows = (
        session.query(Reading)
        .filter(Reading.device_id == device_id, Reading.timestamp >= since)
        .all()
    )

    if len(rows) < 5:
        return []

    df = pd.DataFrame([r.to_dict() for r in rows])
    df["value"] = pd.to_numeric(df["value"])

    mean = df["value"].mean()
    std = df["value"].std()
    threshold = 2.5

    anomalies = df[abs(df["value"] - mean) > threshold * std]

    return [
        {"timestamp": row["timestamp"], "value": row["value"], "z_score": round((row["value"] - mean) / std, 3)}
        for _, row in anomalies.iterrows()
    ]
