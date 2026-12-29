/*
 * Same portable source compiled as C17 or C++20. The fixture compares two
 * bounded canonicalizers for a private unobserved table (ordinary byte CSV).
 * No timings, probing magic flags, or third-party dependencies.
 */
#include <errno.h>
#include <inttypes.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef unsigned char Byte;
typedef struct { size_t bytes, rows, cells, field; } Limits;
typedef struct { Byte *data; size_t len, cap; } Bytes;
typedef struct { size_t start, len; int row_start; } Cell;
typedef struct { Cell *data; size_t len, cap; } Cells;
typedef struct {
    size_t input_bytes, cells, table_records, decoded_bytes,
           classified_bytes, committed_bytes;
} Counts;
typedef struct { int parse_ok, encode_ok, internal_error; Bytes output; } Result;

#ifdef CSV_DIAGNOSTIC
#define BUMP(c, field, qty) ((c)->field += (qty))
#else
#define BUMP(c, field, qty) ((void)(c))
#endif
enum { BAD = 0, GOOD = 1, NO_MEMORY = -1 };

static int delimiter(Byte x) { return x == ',' || x == '\r' || x == '\n'; }
static int grow_size(size_t old, size_t min, size_t maximum, size_t *out) {
    if (min > maximum) return 0;
    if (old >= min) { *out = old; return 1; }
    size_t next = old;
    if (next == 0) next = maximum < 64 ? maximum : 64;
    while (next < min) {
        next = next > maximum / 2 ? maximum : next * 2;
    }
    *out = next;
    return 1;
}
static int append(Bytes *dest, int *limited, size_t cap, const Byte *s, size_t n) {
    if (*limited || n == 0) return GOOD;
    if (n > cap - dest->len) { *limited = 1; return GOOD; }
    const size_t need = dest->len + n;
    if (need > dest->cap) {
        size_t room = 0;
        if (!grow_size(dest->cap, need, cap, &room)) return NO_MEMORY;
        Byte *new_data = (Byte *)realloc(dest->data, room);
        if (!new_data) return NO_MEMORY;
        dest->data = new_data; dest->cap = room;
    }
    memcpy(dest->data + dest->len, s, n);
    dest->len = need;
    return GOOD;
}
static int append_cell(Cells *dest, size_t max_cells, size_t start, size_t len, int new_row) {
    const size_t need = dest->len + 1;
    if (need > dest->cap) {
        const size_t safe_max = SIZE_MAX / sizeof(Cell);
        const size_t max = safe_max < max_cells ? safe_max : max_cells;
        size_t cnt = 0;
        if (!grow_size(dest->cap, need, max, &cnt)) return NO_MEMORY;
        Cell *a = (Cell *)realloc(dest->data, cnt * sizeof(Cell));
        if (!a) return NO_MEMORY;
        dest->data = a; dest->cap = cnt;
    }
    Cell c = {start, len, new_row};
    dest->data[dest->len] = c;
    dest->len = need;
    return GOOD;
}
static int output_separator(Bytes *out, int *limited, size_t cap, int crlf,
                            int row_start, size_t field_number) {
    static const Byte crlf_bytes[] = {13,10};
    static const Byte comma = ',';
    if (field_number == 0) return GOOD;
    if (!row_start) return append(out, limited, cap, &comma, 1);
    return append(out, limited, cap, crlf_bytes + (crlf ? 0 : 1), crlf ? 2u : 1u);
}

/* If decoded != NULL it points at n bytes of scratch. Only accepted decoded
 * bytes are written; the total never exceeds the size of the raw input and
 * every in-progress quoted write also consumes at least one input byte. The
 * scan emits neither partial table nor output to the caller. */
static inline int parse(const Byte *src, size_t n, Limits lim, int materialize,
                        Byte *decoded, Cells *table, Bytes *out, int *limited,
                        size_t cap, int crlf, Counts *stat) {
    size_t j = 0, done_rows = 0, cells = 0, decoded_used = 0;
    int row_start = 1;
    BUMP(stat, input_bytes, n); /* input size, NOT bytes read */
    while (j < n || (j == n && n && src[n - 1] == ',')) {
        if (cells == lim.cells) return BAD;
        size_t a = j, b = j, decoded_len = 0;
        const int final_empty = j == n;
        if (!final_empty && src[j] == '"') {
            ++j;
            int needs_quote = 0, closed = 0;
            while (j < n) {
                const Byte c = src[j];
                if (c == '"') {
                    if (j + 1 < n && src[j + 1] == '"') {
                        if (decoded_len == lim.field) return BAD;
                        if (materialize) decoded[decoded_used + decoded_len] = '"';
                        ++decoded_len;
                        needs_quote = 1;
                        j += 2;
                        continue;
                    }
                    b = j++;
                    if (j < n && !delimiter(src[j])) return BAD;
                    if (needs_quote) b = j;
                    else ++a;
                    closed = 1;
                    break;
                }
                if (decoded_len == lim.field) return BAD;
                if (materialize) decoded[decoded_used + decoded_len] = c;
                ++decoded_len;
                needs_quote |= delimiter(c);
                ++j;
            }
            if (!closed) return BAD;
        } else if (!final_empty) {
            while (j < n && !delimiter(src[j])) {
                if (src[j] == '"' || j - a == lim.field) return BAD;
                ++j;
            }
            b = j;
            decoded_len = b - a;
            if (materialize && decoded_len) memcpy(decoded + decoded_used, src + a, decoded_len);
        }
        if (row_start && done_rows >= lim.rows) return BAD;
        if (materialize) {
            if (append_cell(table, lim.cells, decoded_used, decoded_len, row_start) != GOOD)
                return NO_MEMORY;
            decoded_used += decoded_len;
            BUMP(stat, decoded_bytes, decoded_len);
            BUMP(stat, table_records, 1);
        } else {
            if (output_separator(out, limited, cap, crlf, row_start, cells) != GOOD ||
                append(out, limited, cap, src + a, b - a) != GOOD)
                return NO_MEMORY;
        }
        ++cells;
        BUMP(stat, cells, 1);
        row_start = 0;
        if (final_empty) break;
        if (j < n) {
            const Byte d = src[j++];
            if (d != ',') {
                ++done_rows;
                row_start = 1;
                if (d == '\r' && j < n && src[j] == '\n') ++j;
            }
        }
    }
    return GOOD;
}
static int encode_materialized(const Byte *decoded, const Cells *table, Bytes *out,
                               int *limited, size_t cap, int crlf, Counts *stat) {
    static const Byte dq = '"';
    for (size_t i = 0; i < table->len && !*limited; ++i) {
        const Cell c = table->data[i];
        const Byte *value = decoded + c.start;
        if (output_separator(out, limited, cap, crlf, c.row_start, i) != GOOD)
            return NO_MEMORY;
        if (*limited) break;
        int quote = 0;
        for (size_t b = 0; b < c.len; ++b)
            quote |= (value[b] == dq || delimiter(value[b]));
        BUMP(stat, classified_bytes, c.len);
        if (!quote) {
            if (append(out, limited, cap, value, c.len) != GOOD) return NO_MEMORY;
        } else {
            if (append(out, limited, cap, &dq, 1) != GOOD) return NO_MEMORY;
            size_t start = 0;
            while (start < c.len && !*limited) {
                const Byte *escaped = (const Byte *)memchr(value + start, dq, c.len - start);
                const size_t end = escaped ? (size_t)(escaped - value) + 1 : c.len;
                if (append(out, limited, cap, value + start, end - start) != GOOD ||
                    (escaped && append(out, limited, cap, &dq, 1) != GOOD))
                    return NO_MEMORY;
                start = end;
            }
            if (append(out, limited, cap, &dq, 1) != GOOD) return NO_MEMORY;
        }
    }
    return GOOD;
}

/* In-memory test seam, distinct from file setup and reporting below.
 * Allocation failure is an excluded experiment infrastructure condition. */
static Result transform(const Byte *src, size_t n, const int32_t knobs[6],
                        int materialize, Counts *stat) {
    Result r = {0, 0, 0, {NULL, 0, 0}};
    if (knobs[0] < 0 || knobs[1] < 1 || knobs[2] < 1 || knobs[3] < 0 ||
        n > (size_t)knobs[0])
        return r;
    const Limits lim = {(size_t)knobs[0], (size_t)knobs[1],
                        (size_t)knobs[2], (size_t)knobs[3]};
    const size_t cap = knobs[4] < 0 ? 0 : (size_t)knobs[4];
    const int crlf = knobs[5] == 1;
    int limited = knobs[4] < 0 || (knobs[5] != 0 && knobs[5] != 1);
    int status;
    if (materialize) {
        /* Preallocating at most the source length yields a strong pooled
           baseline: no artificial malloc/realloc in the decode inner loop. */
        Byte *decoded = (Byte *)malloc(n ? n : 1);
        Cells table = {NULL, 0, 0};
        if (!decoded) { r.internal_error = 1; return r; }
        status = parse(src, n, lim, 1, decoded, &table, &r.output, &limited,
                       cap, crlf, stat);
        r.parse_ok = status == GOOD;
        if (r.parse_ok && !limited)
            status = encode_materialized(decoded, &table, &r.output, &limited, cap, crlf, stat);
        free(table.data);
        free(decoded);
    } else {
        status = parse(src, n, lim, 0, NULL, NULL, &r.output, &limited,
                       cap, crlf, stat);
        r.parse_ok = status == GOOD;
    }
    r.internal_error = status == NO_MEMORY;
    r.encode_ok = status == GOOD && r.parse_ok && !limited;
    if (!r.encode_ok) {
        free(r.output.data);r.output.data = NULL;r.output.len = 0;r.output.cap = 0;
    }
    BUMP(stat, committed_bytes, r.output.len);
    return r;
}

static int integer(const char *s, int32_t *out) {
    char *end = NULL;
    errno = 0;
    const long v = strtol(s, &end, 10);
    if (errno || end == s || *end || v < INT32_MIN || v > INT32_MAX) return 0;
    *out = (int32_t)v;
    return 1;
}
static int file_input(const char *name, Byte **buf, size_t *len) {
    FILE *f = fopen(name, "rb");
    if (!f) return 0;
    if (fseek(f, 0, SEEK_END)) { fclose(f); return 0; }
    const long filesize = ftell(f);
    if (filesize < 0 || filesize > INT32_MAX || fseek(f, 0, SEEK_SET)) { fclose(f); return 0; }
    const size_t size = (size_t)filesize;
    Byte *data = (Byte *)malloc(size ? size : 1);
    if (!data) { fclose(f); return 0; }
    const size_t got = fread(data, 1, size, f);
    const int close_status = fclose(f);
    if (got != size || close_status) { free(data);return 0; }
    *buf = data;*len = size;
    return 1;
}
int main(int argc, char **argv) {
    if (argc != 9) return 2;
    int32_t caps[6];
    for (int i = 0; i < 6; ++i) if (!integer(argv[i + 2], caps + i)) return 2;
    const int mat = strcmp(argv[8], "materialized") == 0;
    if (!mat && strcmp(argv[8], "fused") != 0) return 2;
    Byte *input = NULL;
    size_t n = 0;
    if (!file_input(argv[1], &input, &n)) return 2;
    Counts c = {0, 0, 0, 0, 0, 0};
    Result r = transform(input, n, caps, mat, &c);
    free(input);
    if (r.internal_error) return 2;
    int ok = printf("%d|%d|%zu|", r.parse_ok, r.encode_ok, r.output.len) > 0;
    if (r.output.len && fwrite(r.output.data, 1, r.output.len, stdout) != r.output.len)
        ok = 0;
#ifdef CSV_DIAGNOSTIC
    fprintf(stderr, "%zu|%zu|%zu|%zu|%zu|%zu\n", c.input_bytes, c.cells,
            c.table_records, c.decoded_bytes, c.classified_bytes, c.committed_bytes);
#endif
    free(r.output.data);
    return ok && fflush(stdout) == 0 ? 0 : 2;
}
