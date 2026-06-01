#!/usr/bin/env python3
"""
Serial -> MQTT bridge for the STM32N6 person-counter.

The board prints lines like:
    MQTT_JSON:{"event_type":"queue_update","location_type":"gate",...}

This script reads those lines from the USB-UART (ST-LINK VCP), injects an
event_id (uuid4) and an ISO-8601 UTC timestamp, and publishes the result to the
broker over TLS -- the equivalent of the mosquitto_pub command you tested.

Requirements:
    pip install pyserial paho-mqtt

Run:
    python mqtt_bridge.py --port COM7          # Windows
    python mqtt_bridge.py --port /dev/ttyACM0  # Linux
"""

import argparse
import json
import os
import ssl
import uuid
from datetime import datetime, timezone

import serial
import paho.mqtt.client as mqtt

# ===========================================================================
# Broker settings.
#
# Set these via environment variables or command-line args:
#   MQTT_BROKER_HOST (default: localhost)
#   MQTT_BROKER_PORT (default: 8883)
#   MQTT_USER (default: services)
#   MQTT_PASS (default: dragao_mqtt_2026)
#   MQTT_CA_CERT (default: ./ca.crt)
#   MQTT_TOPIC (default: stadium/events/queues)
#
# >>> TO POINT AT THE VM: set MQTT_BROKER_HOST to the VM IP.
# ===========================================================================

BROKER_HOST = os.getenv("MQTT_BROKER_HOST", "localhost")
BROKER_PORT = int(os.getenv("MQTT_BROKER_PORT", "8883"))
MQTT_USER   = os.getenv("MQTT_USER", "services")
MQTT_PASS   = os.getenv("MQTT_PASS", "dragao_mqtt_2026")
CA_CERT     = os.getenv("MQTT_CA_CERT", "./ca.crt")
TOPIC       = os.getenv("MQTT_TOPIC", "stadium/events/queues")

SERIAL_PREFIX = "MQTT_JSON:"


def build_event(board_json: dict) -> dict:
    """Add the fields the board cannot generate (no RTC / no UUID)."""
    board_json["event_id"] = str(uuid.uuid4())
    board_json["timestamp"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return board_json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True, help="Serial port, e.g. COM7 or /dev/ttyACM0")
    ap.add_argument("--baud", type=int, default=115200)
    args = ap.parse_args()

    client = mqtt.Client()
    client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.tls_set(ca_certs=CA_CERT, tls_version=ssl.PROTOCOL_TLS_CLIENT)
    # If the broker cert CN does not match the host (e.g. self-signed for an IP),
    # uncomment the next line to skip hostname verification:
    # client.tls_insecure_set(True)
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=30)
    client.loop_start()
    print(f"[bridge] connected to {BROKER_HOST}:{BROKER_PORT}, topic '{TOPIC}'")

    with serial.Serial(args.port, args.baud, timeout=1) as ser:
        print(f"[bridge] reading {args.port} @ {args.baud}")
        while True:
            raw = ser.readline().decode("utf-8", errors="replace").strip()
            if not raw.startswith(SERIAL_PREFIX):
                continue
            payload = raw[len(SERIAL_PREFIX):]
            try:
                board_json = json.loads(payload)
            except json.JSONDecodeError:
                print(f"[bridge] bad JSON: {payload}")
                continue
            event = build_event(board_json)
            msg = json.dumps(event)
            client.publish(TOPIC, msg, qos=0)
            print(f"[bridge] -> {TOPIC}  queue_length={event.get('queue_length')}")


if __name__ == "__main__":
    main()
