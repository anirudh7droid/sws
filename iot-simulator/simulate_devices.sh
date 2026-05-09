#!/bin/sh

BROKER="${BROKER:-localhost}"
PORT=1883

DEVICES="
device_001:temperature:Room_A:15:80
device_002:temperature:Room_B:15:80
device_003:humidity:Room_A:20:95
device_004:humidity:Room_B:20:95
device_005:pressure:Outdoor:950:1050
device_006:moisture:Soil_A:10:90
device_007:co2:Room_A:400:2000
device_008:temperature:Server_Room:18:90
device_009:humidity:Greenhouse:30:99
device_010:moisture:Soil_B:10:90
"

rand_between() {
    min=$1
    max=$2
    range=$((max - min))
    echo $((min + RANDOM % range))
}

rand_float() {
    integer=$(rand_between $1 $2)
    decimal=$((RANDOM % 100))
    echo "${integer}.${decimal}"
}

publish() {
    device_id=$1
    sensor_type=$2
    location=$3
    value=$4
    timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

    topic="iot/devices/${device_id}/${sensor_type}"
    payload="{\"device_id\":\"${device_id}\",\"sensor_type\":\"${sensor_type}\",\"location\":\"${location}\",\"value\":${value},\"timestamp\":\"${timestamp}\"}"

    mosquitto_pub -h "$BROKER" -p "$PORT" -t "$topic" -m "$payload"
}

sleep 5

echo "IoT Device Simulator starting - 10 devices active"

while true; do
    for entry in $DEVICES; do
        id=$(echo "$entry" | cut -d: -f1)
        stype=$(echo "$entry" | cut -d: -f2)
        loc=$(echo "$entry" | cut -d: -f3)
        min_val=$(echo "$entry" | cut -d: -f4)
        max_val=$(echo "$entry" | cut -d: -f5)

        value=$(rand_float "$min_val" "$max_val")
        publish "$id" "$stype" "$loc" "$value"
    done

    sleep_time=$((2 + RANDOM % 4))
    sleep "$sleep_time"
done
