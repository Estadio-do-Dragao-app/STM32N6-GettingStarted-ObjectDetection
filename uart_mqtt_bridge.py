#!/usr/bin/env python3
"""
UART → MQTT bridge for STM32N6570-DK person detection firmware.

The firmware prints lines like:
    MQTT_JSON:{"event_type":"crowd_density","level":0,"grid_data":[...],...}

This script reads from a serial port and publishes the JSON payload to the
MQTT broker configured in app_config.h.

Usage:
    pip install pyserial paho-mqtt
    python3 uart_mqtt_bridge.py --port /dev/ttyUSB0 --broker 192.168.1.10
"""

import argparse
import json
import os
import ssl
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
import serial
import paho.mqtt.client as mqtt

MQTT_TOPICS  = ["stadium/events/congestion", "stadium/events/all"]
BAUD_RATE    = 115200
PREFIX       = "MQTT_JSON:"
ROIS_PATH    = Path(__file__).resolve().parent.parent / "Input-Processor" / "rois.json"


def _load_env_file(path: Path) -> dict:
    values = {}
    if not path.exists():
        return values

    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")
    return values


def _load_root_env() -> dict:
    repo_root = Path(__file__).resolve().parent.parent
    return _load_env_file(repo_root / ".env")


def _detect_default_broker() -> str:
    env_host = os.getenv("MQTT_BROKER_HOST")
    if env_host:
        return env_host

    env = _load_root_env()
    return env.get("VM_IP", "localhost")


def _detect_default_port() -> int:
    env_port = os.getenv("VM_MQTT_PORT")
    if env_port:
        return int(env_port)

    env = _load_root_env()
    return int(env.get("VM_MQTT_PORT", 8883))


def _detect_ca_cert() -> str:
    env_ca = os.getenv("VM_MQTT_CA_CERT")
    if env_ca:
        return env_ca

    env = _load_root_env()
    return env.get("VM_MQTT_CA_CERT", "")


def load_rois(camera_id: str) -> list:
    try:
        all_rois = json.loads(ROIS_PATH.read_text())
        rois = all_rois.get(camera_id, [])
        if rois:
            print(f"[bridge] ROIs carregadas para {camera_id}: {[r['id'] for r in rois]}")
        else:
            print(f"[bridge] Sem ROIs para {camera_id} em {ROIS_PATH}")
        return rois
    except Exception as e:
        print(f"[bridge] Erro ao carregar ROIs: {e}", file=sys.stderr)
        return []


def main():
    parser = argparse.ArgumentParser(description="STM32N6 UART → MQTT bridge")
    parser.add_argument("--port",      required=True,                    help="Serial port (e.g. /dev/ttyUSB0 or COM3)")
    parser.add_argument("--broker",    default=_detect_default_broker(), help="MQTT broker IP/host")
    parser.add_argument("--port-mqtt", type=int, default=_detect_default_port(), help="MQTT broker port")
    parser.add_argument("--ca-cert",   default=_detect_ca_cert(),        help="Path to CA certificate for TLS")
    parser.add_argument("--topic",     default=",".join(MQTT_TOPICS),    help="MQTT topic(s), separados por vírgula")
    parser.add_argument("--congestion-camera-id", default="node_1780334178124", help="Camera ID para o evento crowd_density/congestion")
    parser.add_argument("--queue-camera-id",      default="node_1777203974439",  help="Camera ID para queue_update")
    parser.add_argument("--baud",      type=int, default=BAUD_RATE,      help="Serial baud rate")
    parser.add_argument("--verbose",   action="store_true",              help="Print every published payload")
    args = parser.parse_args()

    env = _load_root_env()
    user = os.getenv("MQTT_USER") or env.get("MQTT_USER", "")
    passwd = os.getenv("MQTT_PASS") or env.get("MQTT_PASS", "")

    topics = [t.strip() for t in args.topic.split(",")]
    rois   = load_rois(args.queue_camera_id)

    print(f"[bridge] Configuração:")
    print(f"         Serial       : {args.port} @ {args.baud} baud")
    print(f"         Broker       : {args.broker}:{args.port_mqtt}")
    print(f"         Tópicos      : {', '.join(topics)}")
    print(f"         Congestion Cam ID : {args.congestion_camera_id} (crowd_density)")
    print(f"         Queue Cam ID      : {args.queue_camera_id} (queue_update)")
    print(f"         User         : {user or '(nenhum)'}")

    mqttc = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="uart-bridge")
    if user and passwd:
        mqttc.username_pw_set(user, passwd)
    if args.port_mqtt == 8883 or args.ca_cert:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        mqttc.tls_set_context(ctx)
        print(f"[bridge] TLS ativado (certificado self-signed aceite)")

    def on_connect(client, userdata, flags, rc, *a):
        if rc == 0:
            print(f"[bridge] Ligado ao broker MQTT {args.broker}:{args.port_mqtt}")
        else:
            print(f"[bridge] Falha na ligação ao broker (rc={rc})", file=sys.stderr)

    def on_disconnect(client, userdata, rc, *a):
        if rc != 0:
            print(f"[bridge] Ligação perdida (rc={rc}) — a reconectar...", file=sys.stderr)

    mqttc.on_connect = on_connect
    mqttc.on_disconnect = on_disconnect

    mqttc.connect(args.broker, args.port_mqtt, keepalive=60)
    mqttc.loop_start()

    try:
        ser = serial.Serial(args.port, args.baud, timeout=2)
        print(f"[bridge] A ler serial {args.port} @ {args.baud} baud — aguarda dados do STM32...")
    except serial.SerialException as e:
        print(f"[bridge] ERRO ao abrir porta serial: {e}", file=sys.stderr)
        sys.exit(1)

    published = 0
    skipped   = 0

    try:
        while True:
            try:
                raw = ser.readline()
            except serial.SerialException as e:
                print(f"[bridge] Erro de leitura serial: {e}", file=sys.stderr)
                break

            if not raw:
                continue

            try:
                line = raw.decode("utf-8", errors="replace").rstrip()
            except Exception:
                continue

            if not line.startswith(PREFIX):
                print(f"[uart]   {line}")
                continue

            payload = line[len(PREFIX):]

            try:
                data = json.loads(payload)
            except json.JSONDecodeError as e:
                skipped += 1
                print(f"[bridge] JSON inválido ignorado ({e}): {payload[:80]}", file=sys.stderr)
                continue

            event_type = data.get("event_type", "")

            # Injetar campos obrigatórios em falta e normalizar metadata para Dict[str, str]
            data.setdefault("event_id", str(uuid.uuid4()))
            data.setdefault("timestamp", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
            data["metadata"] = {k: str(v) for k, v in data.get("metadata", {}).items()}
            data["metadata"].setdefault("camera_id", args.queue_camera_id)

            total_people = data.get("total_people", data.get("queue_length", 0))
            camera_id    = data.get("metadata", {}).get("camera_id", args.queue_camera_id)
            wait_time    = data.get("metadata", {}).get("wait_time_sec", 0)

            # Injetar grid_data sintético com coordenadas do Jorge (lon/lat geográficas)
            if not data.get("grid_data"):
                data["grid_data"] = [{"x": 135.09, "y": 62.54, "count": total_people}]

            if event_type == "queue_update":
                # 1. Enriquecer queue_update com location_type e location_id
                data["location_type"] = "food"
                data["location_id"] = args.queue_camera_id
                queue_payload = json.dumps(data)
                mqttc.publish("stadium/events/queues", queue_payload, qos=0)
                print(f"[mqtt→]  #{published+1:04d} | queue_update | pessoas={total_people} | cam={camera_id} | tópico=stadium/events/queues")

                # 2. Gera crowd_density sintético para congestion + all
                crowd_event = {
                    "event_id": str(uuid.uuid4()),
                    "event_type": "crowd_density",
                    "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "level": 0,
                    "grid_data": [{"x": 135.09, "y": 62.54, "count": total_people}],
                    "total_people": int(total_people),
                    "metadata": {
                        "camera_id": args.congestion_camera_id,
                        "coordinate_unit": "meters",
                        "wait_time_sec": str(wait_time),
                    },
                }
                crowd_payload = json.dumps(crowd_event)
                for topic in topics:
                    mqttc.publish(topic, crowd_payload, qos=0)
                print(f"[mqtt→]  #{published+1:04d} | crowd_density | pessoas={total_people} | cam={args.congestion_camera_id} | tópicos={', '.join(topics)}")
            else:
                payload = json.dumps(data)
                for topic in topics:
                    mqttc.publish(topic, payload, qos=0)
                print(f"[mqtt→]  #{published+1:04d} | {event_type} | pessoas={total_people} | cam={camera_id} | tópicos={', '.join(topics)}")

            published += 1

            if args.verbose:
                print(f"         payload: {payload}")

    except KeyboardInterrupt:
        print(f"\n[bridge] Parado. Publicados: {published} | Ignorados: {skipped}")
    finally:
        ser.close()
        mqttc.loop_stop()
        mqttc.disconnect()


if __name__ == "__main__":
    main()
