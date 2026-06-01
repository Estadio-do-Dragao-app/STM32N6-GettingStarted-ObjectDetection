/**
 ******************************************************************************
 * @file    app_config.h
 * @author  GPM Application Team
 *
 ******************************************************************************
 * @attention
 *
 * Copyright (c) 2023 STMicroelectronics.
 * All rights reserved.
 *
 * This software is licensed under terms that can be found in the LICENSE file
 * in the root directory of this software component.
 * If no LICENSE file comes with this software, it is provided AS-IS.
 *
 ******************************************************************************
 */

#ifndef APP_CONFIG
#define APP_CONFIG

#include "arm_math.h"

#define USE_DCACHE

/*Defines: CMW_MIRRORFLIP_NONE; CMW_MIRRORFLIP_FLIP; CMW_MIRRORFLIP_MIRROR; CMW_MIRRORFLIP_FLIP_MIRROR;*/
#define CAMERA_FLIP CMW_MIRRORFLIP_NONE

#define ASPECT_RATIO_CROP       (1) /* Crop both pipes to nn input aspect ratio; Original aspect ratio kept */
#define ASPECT_RATIO_FIT        (2) /* Resize both pipe to NN input aspect ratio; Original aspect ratio not kept */
#define ASPECT_RATIO_FULLSCREEN (3) /* Resize camera image to NN input size and display a maximized image. See Doc/Build-Options.md#aspect-ratio-mode */
#define ASPECT_RATIO_MODE ASPECT_RATIO_CROP

/* Model Related Info */
#define POSTPROCESS_TYPE    POSTPROCESS_OD_SSD_UI

/* Color mode */
#define COLOR_BGR (0)
#define COLOR_RGB (1)
#define COLOR_MODE    COLOR_RGB

/* Classes */
#define NB_CLASSES   (1)
#define CLASSES_TABLE const char* classes_table[NB_CLASSES] = {\
	"person"}\

/* I/O configuration */
/* Postprocessing SSD configuration - ssdlite_mobilenetv3small 300x300 int8 */
#define AI_OD_SSD_PP_NB_CLASSES        (2)
#define AI_OD_SSD_PP_TOTAL_DETECTIONS  (3000)
#define AI_OD_SSD_PP_XY_VARIANCE       (0.1f)
#define AI_OD_SSD_PP_WH_VARIANCE       (0.2f)
#define AI_OD_SSD_PP_MAX_BOXES_LIMIT   (64)
#define AI_OD_SSD_PP_CONF_THRESHOLD    (0.55f)
#define AI_OD_SSD_PP_IOU_THRESHOLD     (0.40f)

/* Custom SSD postprocessing (ssd_postprocess.c) */
#define APP_SSDLITE_PRIOR_COUNT  3000
#define APP_SSDLITE_CONF_THRESH  0.35f
#define APP_SSDLITE_NMS_IOU      0.40f
#define APP_SSDLITE_MAX_DETS     64
#define APP_GRID_MAX_POINTS      64

/* ===========================================================================
 * MQTT / queue_update publishing
 * ---------------------------------------------------------------------------
 * The board has no TLS MQTT stack, so it prints the JSON over UART with the
 * prefix "MQTT_JSON:". A host bridge script (mqtt_bridge.py) reads those lines,
 * adds event_id + timestamp, and publishes to the broker over TLS.
 *
 * >>> To point at the VM instead of local: change the broker settings inside
 *     mqtt_bridge.py (BROKER_HOST/PORT/CA_CERT), NOT here. These defines only
 *     control the *payload contents* sent by the board.
 * ========================================================================= */
#define APP_JSON_MAX_LEN          512
#define APP_MQTT_PERIOD_MS        1000          /* publish at most once per second */
#define APP_LOCATION_TYPE         "gate"
#define APP_LOCATION_ID           "Gate-1"
#define APP_CAMERA_ID             "node_1777203974439"
#define APP_SECONDS_PER_PERSON    3             /* wait_time_sec = queue_length * this */

/* Display */
#define WELCOME_MSG_1         "ssdlite_mobilenetv3small_pt_coco_person_300_qdq_int8"
#define WELCOME_MSG_2         "Model Running in STM32 MCU internal memory"

#endif
