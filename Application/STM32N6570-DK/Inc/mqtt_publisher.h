#ifndef MQTT_PUBLISHER_H
#define MQTT_PUBLISHER_H

#include <stdint.h>
#include <stdbool.h>

bool mqtt_pub_init(void);

/* Emits a "queue_update" event over UART (prefixed MQTT_JSON:) for the host
 * bridge to forward to the broker. queue_length is the number of people the
 * model detected in the current frame. */
bool mqtt_pub_queue_update(uint32_t queue_length, uint32_t inference_ms, float avg_confidence);

#endif /* MQTT_PUBLISHER_H */
