#include "mqtt_publisher.h"
#include "app_config.h"

#include <stdio.h>
#include <string.h>

/* This board has no on-chip TLS MQTT stack. The JSON is printed to the UART
 * with the prefix "MQTT_JSON:" and the host bridge (mqtt_bridge.py) publishes
 * it to the broker over TLS.
 *
 * >>> To publish directly from the board (e.g. once Ethernet/lwIP + mbedTLS is
 *     set up for the VM), implement mqtt_publish_payload() with a real MQTT
 *     client here and remove the printf path. The payload format below stays
 *     the same. */

bool mqtt_pub_init(void)
{
  return true;
}

static bool mqtt_publish_payload(const char *payload)
{
  if (!payload) return false;
  /* Host script reads lines starting with MQTT_JSON: and publishes to broker */
  printf("MQTT_JSON:%s\r\n", payload);
  return true;
}

bool mqtt_pub_queue_update(uint32_t queue_length, uint32_t inference_ms, float avg_confidence)
{
  char payload[APP_JSON_MAX_LEN];
  int used;

  /* event_id and timestamp are added by the host bridge (board has no RTC/UUID). */
  used = snprintf(payload, sizeof(payload),
    "{\"event_type\":\"queue_update\","
    "\"location_type\":\"%s\",\"location_id\":\"%s\","
    "\"queue_length\":%lu,\"wait_time_sec\":%lu,"
    "\"metadata\":{\"camera_id\":\"%s\","
    "\"inference_ms\":%lu,\"avg_confidence\":%.3f}}",
    APP_LOCATION_TYPE, APP_LOCATION_ID,
    (unsigned long)queue_length,
    (unsigned long)(queue_length * APP_SECONDS_PER_PERSON),
    APP_CAMERA_ID,
    (unsigned long)inference_ms, (double)avg_confidence);

  if (used < 0 || (size_t)used >= sizeof(payload)) return false;

  return mqtt_publish_payload(payload);
}
