# RTX5060/SM120 Figure 4 风格实验数据归档

整理时间：2026-06-06 CST +0800

本目录只收集实验事实，供后续分析使用。它不写调度策略结论，不把 CLOCK timeline 解释为任何具体调度策略。

## 数据范围

本归档覆盖三个执行包：

- W129 paper-method reproduction：MICRO25 Figure 4(a/b/c) 风格工程复现。
- W141 same-method discriminator execution：同方法边界下的 single-warp control-field 窗口复测和 group0 matched-ready readout。
- W142 same-method controls execution：同方法边界下的活跃集合、显式 mask、frontend/layout、measurement reconstruction、long-run service share 等控制项。

未重新运行硬件实验；所有数据来自现有 run-work、compact artifact 和 supervisor summary。

## 目录结构

- `methods/`：统一方法说明，以及 W129/W141/W142 的差异。
- `code/`：关键 kernel 源文件副本；运行脚本只在 `code/code-index.zh.md` 中记录原始路径。
- `sass/`：关键 SASS 段落、完整 nvdisasm 副本和 patch/disassembly 验证说明。
- `results/`：机器可读索引、原始 timeline CSV 副本、运行日志、patch JSON 和汇总 CSV。
- `provenance/`：来源文件清单、git commit、工作区状态、整理时哈希。

## 字段说明

- `field0`、`field1`、`field4`、`field8`、`field12`、`field17`：历史文件名中的局部标签，正文报告不再用它们解释结果。它们表示 control word bits 41..45（byte5 的 bit1..5）的 5-bit 原始值；按本次分析可读作 `bit45=NoYield`、`bits41..44=Stall counter`。例如 `field4` 等价于 `NoYield=0, Stall=4`，不是把整个 byte5 写成十进制 4。
- `WAIT1`、`WAIT4` 等：CUDA 12.8 反汇编工具在某些 patched 指令后显示的 control annotation。本目录只记录工具显示和实测结果，不声明官方语义。
- `I00`、`I01`：第 0、第 1 个可观察 CLOCK 采样点，来自 `CS2R.32 ..., SR_CLOCKLO`。
- `F00`：紧随 `I00` 的独立 `IADD3` filler，也是 Figure 4(b/c) 风格实验中被称为“第二条指令”的 patch 目标。
- `clock`：原始 `SR_CLOCKLO` 读数。
- `delta_from_trial_min`：同一 trial 中所有活跃 warp CLOCK 读数的最小值归零后的差值，用于给多 warp CLOCK 采样事件排序；它不是某两条指令之间的间隔。
- `active_warps`：该 run 中记录 CLOCK 的 warp 集合。
- `dominant_first4`：64 次或指定次数 trial 中最常见的前四个 CLOCK 事件序列。

## 关键机器可读文件

- `results/experiment_index.csv`：按实验变体列出的主索引。
- `results/timeline_file_inventory.csv`：每个 copied timeline CSV 的行数、worker 和来源。
- `results/summaries/canonical/`：主引用汇总表。W142 中带解释字段的原表已改写为只含观测字段的 `*_observed.csv`。
- `results/timeline_csv/**/_timeline.csv`：每个 trial、warp、sample 的原始 CLOCK/timeline 数据副本。

## 已知数据缺口

- W129 Figure 4(a) raw all-zero 版本有 runtime 和 raw-byte patch-scope 证据，但 CUDA 12.8 不能完整反汇编 patched `NoYield=0, Stall=0` IADD3 filler，因此 opcode/body 等价不能闭合。
- 归档没有比现有 CSV 更细的“每 cycle issue 的真实硬件事件”数据；所有 timeline 均由 lane-0 `SR_CLOCKLO` 采样重构。
- W141/W142 的完整 cubin 二进制、launcher binary 和运行脚本副本未复制进本归档；归档保留关键 kernel 源、patch JSON、run log、timeline CSV 和完整 nvdisasm 文本。原始 cubin、launcher 和运行脚本仍在各 `experiments_fresh/...` 目录中。
- 旧 supervisor 报告全文和评审文本不作为本归档的实验数据输入，未保留在主数据目录；来源路径只记录在 `provenance/provenance.zh.md`。
