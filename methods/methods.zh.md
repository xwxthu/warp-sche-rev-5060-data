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

SM120 当前没有使用 CUAssembler 直接书写 SASS 的路线。本项目使用 CUDA 12.8 生成 SM120 cubin，然后用定位脚本找出 `CLOCK` 和 marker `IADD3` 指令，在 cubin 中修改目标指令 control-word byte5。

`fieldN` 表示把该 byte5 写为十进制数值 `N`。这是本项目局部标签，不是 NVIDIA 官方字段名。patch 后检查：

- cubin 大小不变；
- 修改 offset 与预期 offset 一致；
- 可反汇编时，opcode 和忽略 control annotation 后的指令主体不变；
- runtime status 为 `pass`、`bad_trials=0`、`checksum_mismatch=0`。

## Timeline 重构

每个 `_timeline.csv` 行是一条 `(variant, trial, warp, sample)` 的 CLOCK 记录。后续分析可按 `trial` 分组，用 `delta_from_trial_min` 排序，恢复可观察 CLOCK 采样事件顺序。

注意：timeline 是 CLOCK 采样点顺序，不是硬件对每条 filler 指令的直接观测。filler 的影响通过后续 `I01/I02/...` CLOCK 读数体现。

## W129 差异

W129 复现 Figure 4(a/b/c) 风格变体：

- 4(a) primary：32 个 CLOCK control byte5 写为 `field0`，filler 保持编译器原字段。
- 4(a) raw all-zero：32 个 CLOCK 和 32 个 marker filler control byte5 都写为 `field0`。
- 4(b)：只把 `F00` 从 `field17` 改为 `field4`。
- 4(c)：只把 `F00` 从 `field17` 改为 `field1`。
- 4(c) control：`F00` 保持 `field17`。

## W141 差异

W141 使用同一方法族执行两个部分：

- SMDC03：single active warp `W0`，复测 `field17/1/4/8/12` 对 `I00 -> I01` 的窗口。
- SMDC04：active group0 `0/4/8/12`，对 `field17/1/4/8` 执行 matched-ready timeline readout。


## W142 差异

W142 使用同一方法族执行控制项：

- SMDC05 平移 `warp_id % 4` 活跃集合：`0/4/8/12`、`1/5/9/13`、`2/6/10/14`、`3/7/11/15`。
- SMDC05 explicit mask renaming：`0/4/8/12`、`1/5/9/13`、`2/6/10/14`、`3/7/11/15`、`0/1/2/3`、`4/5/6/7`。
- SMDC05 token/prewarm controls：same-length prewarm 和 field4 comparator。
- SMDC06 frontend/layout controls：warm repeat、prewarm8、padding source layout。
- SMDC07 measurement controls：CLOCK-delta reconstruction 和 two-filler shape。
- SMDC08 long-run：256 trials 的 service share/tail sidecar。

本目录只记录控制项事实和 summary 字段，不写调度策略结论。
