# STM32N6 Person Counter with MQTT Queue Updates

Detecção de pessoas em tempo real com SSD MobileNetV3, transmissão de dados via MQTT para um broker.

## Hardware

- **Board:** STM32N6570-DK
- **Camera:** IMX335 (ou compatível)
- **Model:** SSDLite MobileNetV3-Small (300×300 int8)

## Build (STM32CubeIDE)

1. Abrir o projeto `STM32N6570-DK/STM32CubeIDE/`
2. Build → Build Project
3. Flash via ST-Link

## MQTT Bridge (Host)

O STM32 **não tem TLS nativo**, portanto:
1. Imprime o JSON da detecção por UART com prefixo `MQTT_JSON:`
2. O script `mqtt_bridge.py` no host lê a UART, injeta `event_id` + `timestamp`, e publica no broker com TLS

### Instalação

```bash
pip install pyserial paho-mqtt
```

### Configuração

Copiar `.env.example` para `.env` e preencher:

```bash
cp .env.example .env
# Editar .env com o broker host/port/credenciais
```

Ou usar variáveis de ambiente:
```bash
export MQTT_BROKER_HOST=192.168.x.x   # VM IP
export MQTT_CA_CERT=/path/to/ca.crt
```

### Correr

```bash
python mqtt_bridge.py --port COM7          # Windows
python mqtt_bridge.py --port /dev/ttyACM0  # Linux
```

O script lê linhas do serial e publica events como:
```json
{
  "event_type": "queue_update",
  "location_type": "gate",
  "location_id": "Gate-1",
  "queue_length": 3,
  "wait_time_sec": 9,
  "metadata": {
    "camera_id": "CAM_REAL_GATE_1",
    "inference_ms": 42,
    "avg_confidence": 0.871
  },
  "event_id": "895c02b2-cc31-...",
  "timestamp": "2026-06-01T02:30:00Z"
}
```

## Configuração do Projeto

Ver [`app_config.h`](STM32N6-GettingStarted-ObjectDetection/Application/STM32N6570-DK/Inc/app_config.h) para:
- `APP_LOCATION_ID` — qual gate/sala
- `APP_CAMERA_ID` — ID da câmara
- `APP_SSDLITE_CONF_THRESH` — threshold de confiança do modelo

## Troubleshooting

**"MQTT_JSON: bad JSON"**
- Verificar que o STM32 está a correr e a enviar dados (abrir terminal serial a 115200 baud)

**"Certificate verify failed"**
- Certificado expirado ou path incorreto → atualizar `MQTT_CA_CERT`

**"Connection refused"**
- Broker não está a correr ou IP/porta errados

## Próximos passos

1. Apontar o broker para a VM (mudar `MQTT_BROKER_HOST` no `.env`)
2. Implementar Ethernet + MQTT TLS nativo no STM32 (remove o bridge) — ver comentário em `mqtt_publisher.c`
3. Adicionar RTC real ao board para timestamps precisos (em vez de confiar no host)
