/**
 * @file host_fs.c
 * @brief In-memory fake of the Zephyr file system API for host tests.
 *
 * A handful of files, each with a name and a content buffer, is enough for
 * what the firmware does with the card: append to the activity log, list
 * the root looking for segments and routes, and read a file line by line.
 *
 * host_fs_content() keeps answering with the file the test wrote last, so
 * the tests written before this table still hold.
 */

#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <zephyr/fs/fs.h>

#include "host_fs.h"

#define HOST_FS_FILES       8U
#define HOST_FS_FILE_SIZE   400000U

struct host_file {
    char name[MAX_FILE_NAME + 1U];
    char content[HOST_FS_FILE_SIZE + 1U];
    size_t size;
    size_t durable;     /**< the size a cut leaves: the one of its last close */
    bool used;
};

static struct host_file s_files[HOST_FS_FILES];
static bool s_available = true;
static unsigned int s_open_count;
static int s_last_written = -1;

/** Writes left before they fail, or -1 when they never fail */
static int s_writes_left = -1;

/** Changes left before the power goes, or -1 when it stays (host_fs_cut_after()) */
static int s_changes_left = -1;

/** The power went: every call fails until host_fs_power_cycle() */
static bool s_cut;

/** A file that cannot be reached: its open and its stat fail (host_fs_fail_path()) */
static char s_fail_path[MAX_FILE_NAME + 1U];

static bool unreachable(const char *path)
{
    return (s_fail_path[0] != '\0') && (strcmp(path, s_fail_path) == 0);
}

/** Open file, as the handle of struct fs_file_t points at it */
struct host_open {
    int index;
    size_t pos;
    bool busy;
    bool dirty;     /**< written to: its close is a change of the card */
};

static struct host_open s_open[HOST_FS_FILES];

/** Directory walk: index of the next file to hand out */
static unsigned int s_dir_pos;

/** Open file behind a handle of the shim, which is an index */
static struct host_open *slot_of(const struct fs_file_t *zfp)
{
    if ((zfp->handle < 0) || ((unsigned int)zfp->handle >= HOST_FS_FILES) ||
        !s_open[zfp->handle].busy) {
        return NULL;
    }

    return &s_open[zfp->handle];
}

/** One change of the card, if the power is still there (host_fs_cut_after()) */
static bool change(void)
{
    if (s_cut) {
        return false;
    }
    if (s_changes_left == 0) {
        s_cut = true;
        return false;
    }
    if (s_changes_left > 0) {
        s_changes_left--;
    }

    return true;
}

static int find_file(const char *path)
{
    for (unsigned int i = 0U; i < HOST_FS_FILES; i++) {
        if (s_files[i].used && (strcmp(s_files[i].name, path) == 0)) {
            return (int)i;
        }
    }

    return -1;
}

static int create_file(const char *path)
{
    for (unsigned int i = 0U; i < HOST_FS_FILES; i++) {
        if (!s_files[i].used) {
            s_files[i].used = true;
            (void)strncpy(s_files[i].name, path, MAX_FILE_NAME);
            s_files[i].name[MAX_FILE_NAME] = '\0';
            s_files[i].size = 0U;
            s_files[i].durable = 0U;
            s_files[i].content[0] = '\0';

            return (int)i;
        }
    }

    return -1;
}

void host_fs_reset(void)
{
    (void)memset(s_files, 0, sizeof(s_files));
    (void)memset(s_open, 0, sizeof(s_open));
    s_available = true;
    s_open_count = 0U;
    s_dir_pos = 0U;
    s_last_written = -1;
    s_writes_left = -1;
    s_changes_left = -1;
    s_cut = false;
    s_fail_path[0] = '\0';
}

void host_fs_fail_path(const char *path)
{
    if (path == NULL) {
        s_fail_path[0] = '\0';
    } else {
        (void)strncpy(s_fail_path, path, MAX_FILE_NAME);
        s_fail_path[MAX_FILE_NAME] = '\0';
    }
}

void host_fs_cut_after(int n)
{
    s_changes_left = (n < 0) ? -1 : n;
    s_cut = false;
}

bool host_fs_was_cut(void)
{
    return s_cut;
}

void host_fs_power_cycle(void)
{
    for (unsigned int i = 0U; i < HOST_FS_FILES; i++) {
        s_files[i].size = s_files[i].durable;
        s_open[i].busy = false;
        s_open[i].dirty = false;
    }
    s_changes_left = -1;
    s_cut = false;
}

void host_fs_fail_writes_after(int n)
{
    s_writes_left = (n < 0) ? -1 : n;
}

void host_fs_set_available(bool available)
{
    s_available = available;
}

const char *host_fs_content(void)
{
    static const char empty[] = "";

    if (s_last_written < 0) {
        return empty;
    }
    s_files[s_last_written].content[s_files[s_last_written].size] = '\0';

    return s_files[s_last_written].content;
}

unsigned int host_fs_open_count(void)
{
    return s_open_count;
}

unsigned int host_fs_files_open(void)
{
    unsigned int n = 0U;

    for (unsigned int i = 0U; i < HOST_FS_FILES; i++) {
        if (s_open[i].busy) {
            n++;
        }
    }

    return n;
}

bool host_fs_add_file(const char *path, const char *content)
{
    int idx = find_file(path);

    if (idx < 0) {
        idx = create_file(path);
    }
    if (idx < 0) {
        return false;
    }

    size_t len = strlen(content);

    if (len > HOST_FS_FILE_SIZE) {
        return false;
    }
    /* the content may come from the file itself (host_fs_file_content()) */
    (void)memmove(s_files[idx].content, content, len);
    s_files[idx].size = len;
    s_files[idx].durable = len;
    s_files[idx].content[len] = '\0';

    return true;
}

bool host_fs_add_bytes(const char *path, const void *bytes, size_t len)
{
    int idx = find_file(path);

    if (idx < 0) {
        idx = create_file(path);
    }
    if ((idx < 0) || (len > HOST_FS_FILE_SIZE)) {
        return false;
    }
    (void)memcpy(s_files[idx].content, bytes, len);
    s_files[idx].size = len;
    s_files[idx].durable = len;

    return true;
}

const char *host_fs_file_content(const char *path)
{
    int idx = find_file(path);

    if (idx < 0) {
        return NULL;
    }
    s_files[idx].content[s_files[idx].size] = '\0';

    return s_files[idx].content;
}

unsigned int host_fs_file_count(void)
{
    unsigned int n = 0U;

    for (unsigned int i = 0U; i < HOST_FS_FILES; i++) {
        if (s_files[i].used) {
            n++;
        }
    }

    return n;
}

int fs_open(struct fs_file_t *zfp, const char *file_name, fs_mode_t flags)
{
    s_open_count++;
    if (!s_available) {
        return -ENOTSUP;
    }
    if (s_cut || unreachable(file_name)) {
        return -EIO;
    }

    int idx = find_file(file_name);
    bool truncates = (idx >= 0) && ((flags & FS_O_TRUNC) != 0U);

    if (idx < 0) {
        if ((flags & FS_O_CREATE) == 0U) {
            return -ENOENT;
        }
        if (!change()) {
            return -EIO;
        }
        idx = create_file(file_name);
        if (idx < 0) {
            return -ENOSPC;
        }
    } else if (truncates && !change()) {
        return -EIO;
    } else {
        /* opened as it is: nothing changes on the card */
    }

    unsigned int slot = 0U;

    while ((slot < HOST_FS_FILES) && s_open[slot].busy) {
        slot++;
    }
    if (slot >= HOST_FS_FILES) {
        return -ENFILE;
    }

    s_open[slot].busy = true;
    s_open[slot].dirty = false;
    s_open[slot].index = idx;
    if (truncates) {
        /* the size goes to the directory at once: FatFs clears the entry before its chain */
        s_files[idx].size = 0U;
        s_files[idx].durable = 0U;
    }
    s_open[slot].pos = ((flags & FS_O_APPEND) != 0U) ? s_files[idx].size : 0U;

    zfp->handle = (int)slot;
    zfp->flags = flags;

    return 0;
}

int fs_close(struct fs_file_t *zfp)
{
    struct host_open *open = slot_of(zfp);

    if (s_cut) {
        return -EIO;    /* the power went: nothing of the file reaches the card */
    }
    zfp->handle = -1;
    if (open == NULL) {
        return s_available ? 0 : -ENOTSUP;
    }
    open->busy = false;
    if (!s_available) {
        return -ENOTSUP;
    }
    if (open->dirty) {
        /* the size of a file is written at its close, as FatFs does in f_sync() */
        if (!change()) {
            return -EIO;
        }
        s_files[open->index].durable = s_files[open->index].size;
    }

    return 0;
}

/* cppcheck-suppress constParameterPointer ; the signature of the Zephyr API */
ssize_t fs_read(struct fs_file_t *zfp, void *ptr, size_t size)
{
    if (!s_available) {
        return -ENOTSUP;
    }
    if (s_cut) {
        return -EIO;
    }

    struct host_open *open = slot_of(zfp);

    if (open == NULL) {
        return -EBADF;
    }

    const struct host_file *f = &s_files[open->index];
    size_t n = ((f->size - open->pos) < size) ? (f->size - open->pos) : size;

    (void)memcpy(ptr, &f->content[open->pos], n);
    open->pos += n;

    return (ssize_t)n;
}

/* cppcheck-suppress constParameterPointer ; the signature of the Zephyr API */
ssize_t fs_write(struct fs_file_t *zfp, const void *ptr, size_t size)
{
    if (!s_available) {
        return -ENOTSUP;
    }

    struct host_open *open = slot_of(zfp);

    if (open == NULL) {
        return -EBADF;
    }

    if (s_writes_left == 0) {
        return -EIO;
    }
    if (s_writes_left > 0) {
        s_writes_left--;
    }
    if (!change()) {
        return -EIO;
    }
    open->dirty = true;

    struct host_file *f = &s_files[open->index];

    if ((open->pos + size) > HOST_FS_FILE_SIZE) {
        return -ENOSPC;
    }
    (void)memcpy(&f->content[open->pos], ptr, size);
    open->pos += size;
    if (open->pos > f->size) {
        f->size = open->pos;
    }
    s_last_written = open->index;

    return (ssize_t)size;
}

/* cppcheck-suppress constParameterPointer ; the signature of the Zephyr API */
int fs_seek(struct fs_file_t *zfp, off_t offset, int whence)
{
    if (!s_available) {
        return -ENOTSUP;
    }
    if (s_cut) {
        return -EIO;
    }

    struct host_open *open = slot_of(zfp);

    if (open == NULL) {
        return -EBADF;
    }

    const struct host_file *f = &s_files[open->index];
    size_t base = (whence == FS_SEEK_END) ? f->size
                                          : ((whence == FS_SEEK_CUR) ? open->pos : 0U);

    open->pos = base + (size_t)offset;

    return 0;
}

int fs_stat(const char *path, struct fs_dirent *entry)
{
    if (!s_available) {
        return -ENOTSUP;
    }
    if (s_cut || unreachable(path)) {
        return -EIO;
    }

    int idx = find_file(path);

    if (idx < 0) {
        return -ENOENT;
    }
    (void)strncpy(entry->name, s_files[idx].name, MAX_FILE_NAME);
    entry->name[MAX_FILE_NAME] = '\0';
    entry->type = FS_DIR_ENTRY_FILE;
    entry->size = s_files[idx].size;

    return 0;
}

int fs_mkdir(const char *path)
{
    (void)path;

    return s_available ? 0 : -ENOTSUP;
}

int fs_unlink(const char *path)
{
    if (!s_available) {
        return -ENOTSUP;
    }
    if (s_cut) {
        return -EIO;
    }

    int idx = find_file(path);

    if (idx < 0) {
        return -ENOENT;
    }
    if (!change()) {
        return -EIO;
    }

    s_files[idx].used = false;

    return 0;
}

/*
 * As the FatFs of Zephyr does it (`fatfs_rename()` in subsys/fs/fat_fs.c):
 * a target that is there is deleted first, and then the name changes.
 */
int fs_rename(const char *from, const char *to)
{
    if (!s_available) {
        return -ENOTSUP;
    }
    if (s_cut) {
        return -EIO;
    }

    int idx = find_file(from);

    if (idx < 0) {
        return -ENOENT;
    }
    if (!change()) {
        return -EIO;
    }

    int old = find_file(to);

    if ((old >= 0) && (old != idx)) {
        s_files[old].used = false;
    }
    (void)strncpy(s_files[idx].name, to, MAX_FILE_NAME);
    s_files[idx].name[MAX_FILE_NAME] = '\0';

    return 0;
}

int fs_opendir(struct fs_dir_t *zdp, const char *path)
{
    (void)path;
    if (!s_available) {
        return -ENOTSUP;
    }
    if (s_cut) {
        return -EIO;
    }
    s_dir_pos = 0U;
    zdp->handle = 1;

    return 0;
}

int fs_readdir(struct fs_dir_t *zdp, struct fs_dirent *entry)
{
    (void)zdp;
    if (!s_available) {
        return -ENOTSUP;
    }
    if (s_cut) {
        return -EIO;
    }

    while (s_dir_pos < HOST_FS_FILES) {
        const struct host_file *f = &s_files[s_dir_pos];

        s_dir_pos++;
        if (!f->used) {
            continue;
        }

        /* the firmware lists a directory and gets names without the path */
        const char *name = strrchr(f->name, '/');

        name = (name != NULL) ? (name + 1) : f->name;
        (void)strncpy(entry->name, name, MAX_FILE_NAME);
        entry->name[MAX_FILE_NAME] = '\0';
        entry->type = FS_DIR_ENTRY_FILE;
        entry->size = f->size;

        return 0;
    }

    entry->name[0] = '\0'; /* end of directory */

    return 0;
}

int fs_closedir(struct fs_dir_t *zdp)
{
    zdp->handle = -1;

    return 0;
}
