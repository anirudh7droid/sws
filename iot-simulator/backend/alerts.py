THRESHOLDS = {
    "temperature": {
        "critical_high": 85.0,
        "warning_high": 75.0,
        "warning_low": 5.0,
        "critical_low": 0.0,
        "unit": "°C",
    },
    "humidity": {
        "critical_high": 95.0,
        "warning_high": 90.0,
        "warning_low": 20.0,
        "critical_low": 10.0,
        "unit": "%",
    },
    "pressure": {
        "critical_high": 1045.0,
        "warning_high": 1040.0,
        "warning_low": 955.0,
        "critical_low": 950.0,
        "unit": "hPa",
    },
    "moisture": {
        "critical_high": 90.0,
        "warning_high": 85.0,
        "warning_low": 15.0,
        "critical_low": 10.0,
        "unit": "%",
    },
    "co2": {
        "critical_high": 1800.0,
        "warning_high": 1500.0,
        "warning_low": None,
        "critical_low": None,
        "unit": "ppm",
    },
}


def check_thresholds(device_id, sensor_type, value):
    rules = THRESHOLDS.get(sensor_type)
    if not rules:
        return None

    unit = rules["unit"]

    if rules["critical_high"] and value >= rules["critical_high"]:
        return {
            "severity": "critical",
            "message": f"{device_id} {sensor_type} CRITICAL HIGH: {value}{unit} (threshold: {rules['critical_high']}{unit})",
        }

    if rules["warning_high"] and value >= rules["warning_high"]:
        return {
            "severity": "warning",
            "message": f"{device_id} {sensor_type} WARNING HIGH: {value}{unit} (threshold: {rules['warning_high']}{unit})",
        }

    if rules["critical_low"] is not None and value <= rules["critical_low"]:
        return {
            "severity": "critical",
            "message": f"{device_id} {sensor_type} CRITICAL LOW: {value}{unit} (threshold: {rules['critical_low']}{unit})",
        }

    if rules["warning_low"] is not None and value <= rules["warning_low"]:
        return {
            "severity": "warning",
            "message": f"{device_id} {sensor_type} WARNING LOW: {value}{unit} (threshold: {rules['warning_low']}{unit})",
        }

    return None
