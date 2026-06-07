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

extern "C" __global__ __launch_bounds__(FIG4_WARPS * 32, 1)
void figure4_timeline_probe(uint32_t *out, uint32_t active_selector) {
    const uint32_t tid = threadIdx.x;
    const uint32_t lane = tid & 31u;
    const uint32_t warp = tid >> 5;
    const uint32_t selector = active_selector & 15u;

    __syncthreads();

    const bool active =
#if FIG4_ACTIVE_MODE == 1
        warp == selector;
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
    uint32_t p00, p01, p02, p03, p04, p05, p06, p07;

    const uint32_t seed = 0x13570000u + warp * 0x101u;

#define FIG4_SAMPLE(n, imm)                                                     \
    asm volatile("mov.u32 %0, %%clock;" : "=r"(t##n) :: "memory");            \
    asm volatile("add.u32 %0, %1, " #imm ";" : "=r"(d##n) : "r"(seed) : "memory")

    FIG4_SAMPLE(00, 0x120);
    FIG4_SAMPLE(01, 0x121);
    FIG4_SAMPLE(02, 0x122);
    FIG4_SAMPLE(03, 0x123);
    FIG4_SAMPLE(04, 0x124);
    FIG4_SAMPLE(05, 0x125);
    FIG4_SAMPLE(06, 0x126);
    FIG4_SAMPLE(07, 0x127);
    FIG4_SAMPLE(08, 0x128);
    FIG4_SAMPLE(09, 0x129);
    FIG4_SAMPLE(10, 0x12a);
    FIG4_SAMPLE(11, 0x12b);
    FIG4_SAMPLE(12, 0x12c);
    FIG4_SAMPLE(13, 0x12d);
    FIG4_SAMPLE(14, 0x12e);
    FIG4_SAMPLE(15, 0x12f);
    FIG4_SAMPLE(16, 0x130);
    FIG4_SAMPLE(17, 0x131);
    FIG4_SAMPLE(18, 0x132);
    FIG4_SAMPLE(19, 0x133);
    FIG4_SAMPLE(20, 0x134);
    FIG4_SAMPLE(21, 0x135);
    FIG4_SAMPLE(22, 0x136);
    FIG4_SAMPLE(23, 0x137);
    FIG4_SAMPLE(24, 0x138);
    FIG4_SAMPLE(25, 0x139);
    FIG4_SAMPLE(26, 0x13a);
    FIG4_SAMPLE(27, 0x13b);
    FIG4_SAMPLE(28, 0x13c);
    FIG4_SAMPLE(29, 0x13d);
    FIG4_SAMPLE(30, 0x13e);
    FIG4_SAMPLE(31, 0x13f);

#undef FIG4_SAMPLE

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
    checksum ^= p00 ^ p01 ^ p02 ^ p03 ^ p04 ^ p05 ^ p06 ^ p07;
    out[FIG4_WARPS * FIG4_SAMPLES + warp] = checksum;
}
