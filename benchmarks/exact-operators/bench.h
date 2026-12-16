#ifndef HISTORIA_BENCH_H
#define HISTORIA_BENCH_H

#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#ifdef BENCH_CYCLES
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <unistd.h>
#define BENCH_UNIT "cycles"

/* Count the calling thread's user-mode cycles on the pinned CPU. Refuse
   multiplexed or unavailable counters instead of estimating from GHz. */
static inline double bench_now(void)
{
    static int fd = -1;
    if (fd < 0) {
        struct perf_event_attr attr = {
            .type = PERF_TYPE_HARDWARE, .size = sizeof(attr),
            .config = PERF_COUNT_HW_CPU_CYCLES,
            .exclude_kernel = 1, .exclude_hv = 1, .pinned = 1
        };
        fd = (int)syscall(SYS_perf_event_open, &attr, 0, -1, -1, 0);
        if (fd < 0) {
            perror("perf_event_open");
            exit(EXIT_FAILURE);
        }
    }
    unsigned long long cycles;
    if (read(fd, &cycles, sizeof(cycles)) != (ssize_t)sizeof(cycles)) {
        fputs("hardware cycle counter unavailable\n", stderr);
        exit(EXIT_FAILURE);
    }
    return (double)cycles;
}
#else
#define BENCH_UNIT "ns"

static inline double bench_now(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) {
        perror("clock_gettime");
        exit(EXIT_FAILURE);
    }
    return 1e9 * (double)t.tv_sec + (double)t.tv_nsec;
}

#endif

static inline double bench_median(double samples[5])
{
    for (int i = 1; i < 5; ++i) {
        double x = samples[i];
        int j = i;
        while (j > 0 && samples[j - 1] > x) {
            samples[j] = samples[j - 1];
            --j;
        }
        samples[j] = x;
    }
    return samples[2];
}

#endif
