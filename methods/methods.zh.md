# 实验方法

## 统一测量形态

被测 kernel 使用 16-warp block。lane 0 执行一组 `CLOCK + independent IADD3 filler` 采样序列，其他 lane 或非活跃 warp 退出。每个常规 run 对每个活跃 warp 记录 32 个 `SR_CLOCKLO` 读数；long-run 变体记录 256 trials。

核心采样形态：

```text
I00: CS2R.32 R_t0, SR_CLOCKLO
F00: IADD3 R_d0, ..., 0x120, ...
I01: CS2R.32 R_t1, SR_CLOCKLO
F01: IADD3 R_d1, ..., 0x121, ...
...
I31: CS2R.32 R_t31, SR_CLOCKLO
F31: IADD3 R_d31, ..., 0x13f, ...
```

`F00` 是 Figure 4(b/c) 风格实验中的 patch 目标。它是第一个 CLOCK 后的独立 filler，即该局部采样序列中的第二条指令。

## Control-Word Byte5 Patch

SM120 当前没有使用 CUAssembler 直接书写 SASS 的路线。本项目使用 CUDA 12.8 生成 SM120 cubin，然后用定位脚本找出 `CLOCK` 和 marker `IADD3` 指令，在 cubin 中修改目标指令 control word byte5 内的 5-bit 子字段。

历史文件名里的 `fieldN` 表示把 control word bits 41..45（byte5 的 bit1..5）写为 5-bit 数值 `N`；byte5 的 bit0、bit6、bit7 以及其他 control-word 位保持原值。按本次分析，bit45 表现为 `NoYield` 位，bits41..44 表现为 `Stall counter`。因此 `field17` 等价于 `NoYield=1, Stall=1`，`field1` 等价于 `NoYield=0, Stall=1`，`field4` 等价于 `NoYield=0, Stall=4`。`fieldN` 只是历史局部标签，不是 NVIDIA 官方字段名。`patch_reports/*.patch.json` 中的 `field_shift=41`、`field_width=5` 是该字段位置的记录。patch 后检查：

- cubin 大小不变；
- 修改 offset 与预期 offset 一致；
- 可反汇编时，opcode 和忽略 control annotation 后的指令主体不变；
- runtime status 为 `pass`、`bad_trials=0`、`checksum_mismatch=0`。

## Timeline 重构

每个 `_timeline.csv` 行是一条 `(variant, trial, warp, sample)` 的 CLOCK 记录。后续分析可按 `trial` 分组，用 `delta_from_trial_min` 排序，恢复可观察 CLOCK 采样事件顺序。若要计算同一 warp 的 `I00 -> I01` CLOCK 间隔，则使用同一 `(variant, trial, warp)` 下 `sample=1` 的 `clock` 减去 `sample=0` 的 `clock`；报告中的“中位数”是对 64 次或 256 次 trial 的这些间隔取中位数。

注意：timeline 是 CLOCK 采样点顺序，不是硬件对每条 filler 指令的直接观测。filler 的影响通过后续 `I01/I02/...` CLOCK 读数体现。

## W129 差异

W129 复现 Figure 4(a/b/c) 风格变体：

- 4(a) primary：32 个 CLOCK control 子字段写为 `NoYield=0, Stall=0`，filler 保持编译器原字段。
- 4(a) raw all-zero：32 个 CLOCK 和 32 个 marker filler control 子字段都写为 `NoYield=0, Stall=0`。
- 4(b)：只把 `F00` 从编译器原始 `NoYield=1, Stall=1` 改为 `NoYield=0, Stall=4`。
- 4(c)：只把 `F00` 从编译器原始 `NoYield=1, Stall=1` 改为 `NoYield=0, Stall=1`。
- 4(c) control：`F00` 保持编译器原始 `NoYield=1, Stall=1`。

## W141 差异

W141 使用同一方法族执行两个部分：

- SMDC03：single active warp `W0`，复测 `NoYield/Stall` 设置对 `I00 -> I01` 的窗口。
- SMDC04：active group0 `0/4/8/12`，对 `NoYield=1, Stall=1` 以及 `NoYield=0, Stall=1/4/8` 执行 matched-ready timeline readout。


## W142 差异

W142 使用同一方法族执行控制项：

- SMDC05 平移 `warp_id % 4` 活跃集合：`0/4/8/12`、`1/5/9/13`、`2/6/10/14`、`3/7/11/15`。
- SMDC05 explicit mask renaming：`0/4/8/12`、`1/5/9/13`、`2/6/10/14`、`3/7/11/15`、`0/1/2/3`、`4/5/6/7`。
- SMDC05 token/prewarm controls：same-length prewarm 和 `NoYield=0, Stall=4` comparator。
- SMDC06 frontend/layout controls：warm repeat、prewarm8、padding source layout。
- SMDC07 measurement controls：CLOCK 差值重构和 two-filler shape。
- SMDC08 long-run：256 trials 的 service share/tail sidecar。

本目录只记录控制项事实和 summary 字段，不写调度策略结论。
