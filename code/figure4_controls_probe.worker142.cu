#include <cstdint>

#ifndef FIG4_SAMPLES
#define FIG4_SAMPLES 32
#endif

#ifndef FIG4_WARPS
#define FIG4_WARPS 16
#endif

#ifndef FIG4_ACTIVE_MODE
#define FIG4_ACTIVE_MODE 0
#endif

#ifndef FIG4_LAYOUT_PAD
#define FIG4_LAYOUT_PAD 0
#endif

#ifndef FIG4_TWO_FILLER
#define FIG4_TWO_FILLER 0
#endif

extern "C" __global__ __launch_bounds__(FIG4_WARPS * 32, 1)
void figure4_timeline_probe(uint32_t *out, uint32_t active_selector) {
    const uint32_t tid = threadIdx.x;
    const uint32_t lane = tid & 31u;
    const uint32_t warp = tid >> 5;
    const uint32_t selector = active_selector & 0xffffu;

    __syncthreads();

    const bool active =
#if FIG4_ACTIVE_MODE == 1
        warp == selector;
#elif FIG4_ACTIVE_MODE == 2
        ((selector >> warp) & 1u) != 0u;
#else
        (warp & 3u) == (selector & 3u);
#endif

    if (lane != 0u || !active) {
        return;
    }

    uint32_t t00, t01, t02, t03, t04, t05, t06, t07;
    uint32_t t08, t09, t10, t11, t12, t13, t14, t15;
    uint32_t t16, t17, t18, t19, t20, t21, t22, t23;
    uint32_t t24, t25, t26, t27, t28, t29, t30, t31;
    uint32_t d00, d01, d02, d03, d04, d05, d06, d07;
    uint32_t d08, d09, d10, d11, d12, d13, d14, d15;
    uint32_t d16, d17, d18, d19, d20, d21, d22, d23;
    uint32_t d24, d25, d26, d27, d28, d29, d30, d31;
    uint32_t q00, q01, q02, q03, q04, q05, q06, q07;
    uint32_t q08, q09, q10, q11, q12, q13, q14, q15;
    uint32_t q16, q17, q18, q19, q20, q21, q22, q23;
    uint32_t q24, q25, q26, q27, q28, q29, q30, q31;
    uint32_t p00, p01, p02, p03, p04, p05, p06, p07;

    const uint32_t seed = 0x13570000u + warp * 0x101u;

#if FIG4_LAYOUT_PAD
    asm volatile("add.u32 %0, %1, 0x710;" : "=r"(p00) : "r"(seed) : "memory");
    asm volatile("add.u32 %0, %1, 0x711;" : "=r"(p01) : "r"(seed) : "memory");
    asm volatile("add.u32 %0, %1, 0x712;" : "=r"(p02) : "r"(seed) : "memory");
    asm volatile("add.u32 %0, %1, 0x713;" : "=r"(p03) : "r"(seed) : "memory");
#endif

#if FIG4_TWO_FILLER
#define FIG4_EXTRA(n, imm)                                                     \
    asm volatile("add.u32 %0, %1, " #imm ";" : "=r"(q##n) : "r"(seed) : "memory")
#else
#define FIG4_EXTRA(n, imm) q##n = seed ^ imm
#endif

#define FIG4_SAMPLE(n, imm, extra)                                             \
    asm volatile("mov.u32 %0, %%clock;" : "=r"(t##n) :: "memory");            \
    asm volatile("add.u32 %0, %1, " #imm ";" : "=r"(d##n) : "r"(seed) : "memory"); \
    FIG4_EXTRA(n, extra)

    FIG4_SAMPLE(00, 0x120, 0x320);
    FIG4_SAMPLE(01, 0x121, 0x321);
    FIG4_SAMPLE(02, 0x122, 0x322);
    FIG4_SAMPLE(03, 0x123, 0x323);
    FIG4_SAMPLE(04, 0x124, 0x324);
    FIG4_SAMPLE(05, 0x125, 0x325);
    FIG4_SAMPLE(06, 0x126, 0x326);
    FIG4_SAMPLE(07, 0x127, 0x327);
    FIG4_SAMPLE(08, 0x128, 0x328);
    FIG4_SAMPLE(09, 0x129, 0x329);
    FIG4_SAMPLE(10, 0x12a, 0x32a);
    FIG4_SAMPLE(11, 0x12b, 0x32b);
    FIG4_SAMPLE(12, 0x12c, 0x32c);
    FIG4_SAMPLE(13, 0x12d, 0x32d);
    FIG4_SAMPLE(14, 0x12e, 0x32e);
    FIG4_SAMPLE(15, 0x12f, 0x32f);
    FIG4_SAMPLE(16, 0x130, 0x330);
    FIG4_SAMPLE(17, 0x131, 0x331);
    FIG4_SAMPLE(18, 0x132, 0x332);
    FIG4_SAMPLE(19, 0x133, 0x333);
    FIG4_SAMPLE(20, 0x134, 0x334);
    FIG4_SAMPLE(21, 0x135, 0x335);
    FIG4_SAMPLE(22, 0x136, 0x336);
    FIG4_SAMPLE(23, 0x137, 0x337);
    FIG4_SAMPLE(24, 0x138, 0x338);
    FIG4_SAMPLE(25, 0x139, 0x339);
    FIG4_SAMPLE(26, 0x13a, 0x33a);
    FIG4_SAMPLE(27, 0x13b, 0x33b);
    FIG4_SAMPLE(28, 0x13c, 0x33c);
    FIG4_SAMPLE(29, 0x13d, 0x33d);
    FIG4_SAMPLE(30, 0x13e, 0x33e);
    FIG4_SAMPLE(31, 0x13f, 0x33f);

#undef FIG4_SAMPLE
#undef FIG4_EXTRA

    asm volatile("add.u32 %0, %1, 0x520;" : "=r"(p00) : "r"(seed) : "memory");
    asm volatile("add.u32 %0, %1, 0x521;" : "=r"(p01) : "r"(seed) : "memory");
    asm volatile("add.u32 %0, %1, 0x522;" : "=r"(p02) : "r"(seed) : "memory");
    asm volatile("add.u32 %0, %1, 0x523;" : "=r"(p03) : "r"(seed) : "memory");
    asm volatile("add.u32 %0, %1, 0x524;" : "=r"(p04) : "r"(seed) : "memory");
    asm volatile("add.u32 %0, %1, 0x525;" : "=r"(p05) : "r"(seed) : "memory");
    asm volatile("add.u32 %0, %1, 0x526;" : "=r"(p06) : "r"(seed) : "memory");
    asm volatile("add.u32 %0, %1, 0x527;" : "=r"(p07) : "r"(seed) : "memory");

    const uint32_t base = warp * FIG4_SAMPLES;
    out[base + 0] = t00;
    out[base + 1] = t01;
    out[base + 2] = t02;
    out[base + 3] = t03;
    out[base + 4] = t04;
    out[base + 5] = t05;
    out[base + 6] = t06;
    out[base + 7] = t07;
    out[base + 8] = t08;
    out[base + 9] = t09;
    out[base + 10] = t10;
    out[base + 11] = t11;
    out[base + 12] = t12;
    out[base + 13] = t13;
    out[base + 14] = t14;
    out[base + 15] = t15;
    out[base + 16] = t16;
    out[base + 17] = t17;
    out[base + 18] = t18;
    out[base + 19] = t19;
    out[base + 20] = t20;
    out[base + 21] = t21;
    out[base + 22] = t22;
    out[base + 23] = t23;
    out[base + 24] = t24;
    out[base + 25] = t25;
    out[base + 26] = t26;
    out[base + 27] = t27;
    out[base + 28] = t28;
    out[base + 29] = t29;
    out[base + 30] = t30;
    out[base + 31] = t31;

    uint32_t checksum = warp;
    checksum ^= d00 ^ d01 ^ d02 ^ d03 ^ d04 ^ d05 ^ d06 ^ d07;
    checksum ^= d08 ^ d09 ^ d10 ^ d11 ^ d12 ^ d13 ^ d14 ^ d15;
    checksum ^= d16 ^ d17 ^ d18 ^ d19 ^ d20 ^ d21 ^ d22 ^ d23;
    checksum ^= d24 ^ d25 ^ d26 ^ d27 ^ d28 ^ d29 ^ d30 ^ d31;
    checksum ^= q00 ^ q01 ^ q02 ^ q03 ^ q04 ^ q05 ^ q06 ^ q07;
    checksum ^= q08 ^ q09 ^ q10 ^ q11 ^ q12 ^ q13 ^ q14 ^ q15;
    checksum ^= q16 ^ q17 ^ q18 ^ q19 ^ q20 ^ q21 ^ q22 ^ q23;
    checksum ^= q24 ^ q25 ^ q26 ^ q27 ^ q28 ^ q29 ^ q30 ^ q31;
    checksum ^= p00 ^ p01 ^ p02 ^ p03 ^ p04 ^ p05 ^ p06 ^ p07;
    out[FIG4_WARPS * FIG4_SAMPLES + warp] = checksum;
}
