/**
 * @file host_fs.h
 * @brief Controls the in-memory file system fake used by host tests.
 *
 * One file at a time is enough for the modules under test: every path shares
 * the same content buffer, and host_fs_set_available(false) makes every call
 * fail with -ENOTSUP, like zephyr_app/src/utils/fs_stubs.c on the target.
 */

#ifndef HOST_FS_H
#define HOST_FS_H

#include <stdbool.h>
#include <stddef.h>

/** Empties the fake file and makes the file system available again. */
void host_fs_reset(void);

/** false: every fs_* call fails with -ENOTSUP (no card, no mount). */
void host_fs_set_available(bool available);

/** Bytes written so far (NUL-terminated copy of the fake file). */
const char *host_fs_content(void);

/** Number of fs_open() calls, successful or not. */
unsigned int host_fs_open_count(void);

/** Files open now: opened and not closed yet. */
unsigned int host_fs_files_open(void);

/** Put a file with this content in the fake card; true on success. */
bool host_fs_add_file(const char *path, const char *content);

/** Put a file of raw bytes on the card (a `.RTE` has zeros inside) */
bool host_fs_add_bytes(const char *path, const void *bytes, size_t len);

/** Content of a file, or NULL when it is not there. */
const char *host_fs_file_content(const char *path);

/** How many files the fake card holds. */
unsigned int host_fs_file_count(void);

/**
 * The next @p n writes go through and every one after them fails with
 * -EIO, as a card that goes away in the middle of a file; a negative @p n
 * puts the writes back. host_fs_reset() puts them back too.
 */
void host_fs_fail_writes_after(int n);

/**
 * The power goes after @p n more changes of the card: every fs_* call after
 * them fails with -EIO and changes nothing, as the device is off. A change
 * is an open that creates or truncates a file, a write, the close of a file
 * written to, an unlink and a rename. A negative @p n: the power stays.
 */
void host_fs_cut_after(int n);

/** Whether the power of host_fs_cut_after() went */
bool host_fs_was_cut(void);

/**
 * The boot after the cut, on a file system that writes the size of a file
 * at its close, as FatFs does: a file open for writing keeps the size of
 * its last close (none when it was created or truncated since), the files
 * are no longer open, and the calls work again.
 */
void host_fs_power_cycle(void);

/**
 * The file at @p path cannot be reached, as behind a sector that does not
 * read: its fs_open() and fs_stat() fail with -EIO. NULL reaches it again,
 * and so does host_fs_reset().
 */
void host_fs_fail_path(const char *path);

#endif /* HOST_FS_H */
