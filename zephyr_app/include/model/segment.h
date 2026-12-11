/**
 * @file segment.h
 * @brief Strava Segment management for stravaV10
 *
 * Handles loading, tracking, and competing on Strava segments.
 * Follows MISRA C:2012 guidelines.
 */

#ifndef MODEL_SEGMENT_H
#define MODEL_SEGMENT_H

#include <stdint.h>
#include <stdbool.h>
#include "app_types.h"
#include "model/vecteur.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ==========================================================================
 * Constants
 * ========================================================================== */

/** DIST_ACT of `legacy/source/routes/Segment.h:23` */
#define SEG_ACTIVATE_DIST       50.0f

/** DIST_ACT x MARGE_ACT, the margin the legacy gives the end of a segment */
#define SEG_DEACTIVATE_DIST     75.0f

/** DIST_ALLOC of the legacy: the file is opened at 300 m, not at 3 km */
#define SEG_ALLOC_DIST          300.0f

/** MARGE_DESACT of the legacy: unload at twice the allocation distance */
#define SEG_MARGE_DESACT        2.0f

/** Maximum segment name length */
#define SEG_NAME_MAX_LEN        13U

/* ==========================================================================
 * Type Definitions
 * ========================================================================== */

/** Segment point data (stored in file) */
typedef struct {
    float lat;          /**< Latitude in degrees */
    float lon;          /**< Longitude in degrees */
    float alt;          /**< Altitude in meters */
    float dist;         /**< Cumulative distance */
    float time;         /**< Reference time at this point */
} seg_point_t;

/** Segment file header */
typedef struct {
    char name[SEG_NAME_MAX_LEN];    /**< Segment name */
    uint16_t num_points;            /**< Number of points */
    float total_dist;               /**< Total distance */
    float total_time;               /**< Reference total time */
    float total_elev;               /**< Total elevation gain */
    uint32_t checksum;              /**< File checksum */
} seg_header_t;

/** Segment status callback */
typedef void (*seg_status_callback_t)(const segment_t *seg);

/* ==========================================================================
 * Public Functions
 * ========================================================================== */

/**
 * @brief Initialize segment manager
 * @return APP_OK on success, error code otherwise
 */
app_err_t segment_init(void);

/**
 * @brief Read the segment list from the card, in place of the one there was
 *
 * The list read before is dropped first (segment_unload_all()), so a
 * second reading gives the card as it is now and not the sum of both.
 *
 * @return Number of segments loaded, or negative error code
 */
int segment_load_all(void);

/**
 * @brief Update segments with current position
 * @param loc Current location
 * @return APP_OK on success, error code otherwise
 */
app_err_t segment_update(const loc_data_t *loc);

/**
 * @brief Keep the efforts that beat their reference, in its place
 *
 * A segment finished faster than its reference, by a ride not under half
 * of it (model/segment_record.h), takes the rider's effort as its new
 * reference: in its file, in the format of the legacy, and in memory for a
 * repeat of the climb. The record is written whole to a journal under a
 * temporary name (segment_file_temp_name()) and then over the old file, with
 * no rename; a cut is sorted out at the next segment_load_all(). The legacy
 * only reads segments.
 *
 * In the thread that calls segment_update(), right after it, with the card
 * held: a record is up to one line a point of the slot
 * (CONFIG_GNSS_SEGMENT_POINTS), written a block of 512 B at a time, and a
 * block can wait for the flash to erase 4 KB (segment_set_progress()).
 *
 * @param can_write false drops the records: the card is out or going away
 * @return records written
 */
uint8_t segment_save_records(bool can_write);

/** @brief A finished segment waits for segment_save_records() */
bool segment_has_records(void);

/**
 * @brief Called between two blocks while a record is written or repaired
 *
 * Feeds the watchdog of the caller, as parcours_set_progress() does for the
 * routes, and says whether to go on.
 *
 * @return false to stop: the card is leaving, the record is dropped
 */
typedef bool (*segment_progress_fn)(void);

/** @brief Who to call between two blocks; NULL goes on without a call */
void segment_set_progress(segment_progress_fn fn);

/**
 * @brief Get active segment count
 * @return Number of currently active segments
 */
uint8_t segment_get_active_count(void);

/**
 * @brief Get segment by index
 * @param index Segment index
 * @param seg Pointer to store segment data
 * @return APP_OK on success, error code otherwise
 */
app_err_t segment_get(uint8_t index, segment_t *seg);

/**
 * @brief Get best active segment (for display)
 * @param seg Pointer to store segment data
 * @return APP_OK on success, APP_ERR_NOT_FOUND if none active
 */
app_err_t segment_get_best(segment_t *seg);

/**
 * @brief Get all active segments sorted by score (descending)
 *
 * Returns active segments (SEG_START, SEG_ON, SEG_FIN) sorted by score,
 * with highest score first. This ensures the most relevant segments
 * are displayed first in the UI.
 *
 * @param segs Array to store segments
 * @param max_count Maximum number of segments
 * @return Number of active segments
 */
uint8_t segment_get_active(segment_t *segs, uint8_t max_count);

/**
 * @brief Get nearby segments sorted by distance
 *
 * Returns all loaded segments sorted by distance to current position.
 * Only segments with loaded points are included.
 *
 * @param segs Array to store segments
 * @param max_count Maximum number of segments
 * @param lat Current latitude
 * @param lon Current longitude
 * @return Number of segments returned
 */
uint8_t segment_get_nearby(segment_t *segs, uint8_t max_count, float lat, float lon);

/**
 * @brief Segments the screen should show, best first
 *
 * The ones that are running come first, by score, and then the nearest of
 * the loaded ones, as `Vue::afficheSegment()` of the legacy picks them.
 *
 * @param index Array for the indexes of the segments
 * @param max Size of @p index
 * @param lat Current latitude
 * @param lon Current longitude
 * @return Number of indexes written
 */
uint8_t segment_get_screen_list(uint8_t *index, uint8_t max, float lat, float lon);

/**
 * @brief Points a loaded segment holds, or 0 when it has none
 * @param index Segment index
 */
uint16_t segment_point_count(uint8_t index);

/**
 * @brief One point of a loaded segment
 *
 * @param index Segment index
 * @param i Point, from 0 to segment_point_count() - 1
 * @param out Where to copy the point
 * @return true when the point exists
 */
bool segment_point_at(uint8_t index, uint16_t i, point_t *out);

/**
 * @brief Register callback for segment status changes
 * @param callback Function to call on status change
 * @return APP_OK on success, error code otherwise
 */
app_err_t segment_register_callback(seg_status_callback_t callback);

/**
 * @brief Get distance to nearest segment start
 * @return Distance in meters, or -1 if no segments
 */
float segment_get_nearest_distance(void);

/**
 * @brief Get total loaded segment count
 * @return Number of loaded segments
 */
uint16_t segment_get_total_count(void);

/**
 * @brief Check if any segment is active
 * @return true if at least one segment is active
 */
bool segment_is_any_active(void);

/**
 * @brief Reset all segment states
 */
void segment_reset_all(void);

/**
 * @brief Unload all segments
 */
void segment_unload_all(void);

/**
 * @brief Dynamic segment allocator - loads/unloads segments based on distance
 *
 * Based on legacy segment_allocator() from sd_functions.cpp.
 * Loads segment points when user is within SEG_ALLOC_DIST of segment start.
 * Unloads when user is farther than SEG_MARGE_DESACT * SEG_ALLOC_DIST.
 *
 * @param lat Current latitude
 * @param lon Current longitude
 * @return Distance to this segment, or negative on error
 */
float segment_allocator(uint16_t seg_idx, float lat, float lon);

/**
 * @brief Run allocator for all segments
 * @param lat Current latitude
 * @param lon Current longitude
 * @return Distance to nearest segment
 */
float segment_run_allocator(float lat, float lon);

#ifdef __cplusplus
}
#endif

#endif /* MODEL_SEGMENT_H */
