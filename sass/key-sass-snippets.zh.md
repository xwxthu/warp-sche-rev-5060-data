# 关键 SASS 段落

完整 `nvdisasm` 文本副本在 `sass/full_disasm/`。本文件只列出与 I00/F00/I01 形态和 `NoYield/Stall` control 子字段 patch 直接相关的段落。

## W129 / 编译器原始控制

来源：`sass/full_disasm/case_c_second_field17_no_yield_control.nvdisasm.txt`

```text
/*00b0*/ CS2R.32 R0, SR_CLOCKLO                              ?WAIT3_END_GROUP;
/*00c0*/ IADD3 R46, PT, PT, R6.reuse, 0x120, RZ              ?trans1;
/*00d0*/ CS2R.32 R19, SR_CLOCKLO                             ?trans1;
/*00e0*/ IADD3 R48, PT, PT, R6.reuse, 0x121, RZ              ?trans1;
/*00f0*/ CS2R.32 R17, SR_CLOCKLO                             ?trans1;
/*0100*/ IADD3 R50, PT, PT, R6.reuse, 0x122, RZ              ?trans1;
```

这里 `I00` 是 `0x00b0` 的 `CS2R.32 ... SR_CLOCKLO`，`F00` 是 `0x00c0` 的 `IADD3 ... 0x120`，`I01` 是 `0x00d0` 的 `CS2R.32 ... SR_CLOCKLO`。`F00` 的 control word bits 41..45 保持编译器原始值 `10001b`，即 `NoYield=1, Stall=1`；反汇编显示为 `?trans1`。

## W129 / NoYield=0, Stall=1 变体

来源：`sass/full_disasm/case_c_second_field1_yield_candidate.nvdisasm.txt`

```text
/*00b0*/ CS2R.32 R0, SR_CLOCKLO                              ?WAIT3_END_GROUP;
/*00c0*/ IADD3 R46, PT, PT, R6, 0x120, RZ                    ?WAIT1_END_GROUP ?BATCH_START;
/*00d0*/ CS2R.32 R19, SR_CLOCKLO                             ?trans1;
/*00e0*/ IADD3 R48, PT, PT, R6.reuse, 0x121, RZ              ?trans1;
/*00f0*/ CS2R.32 R17, SR_CLOCKLO                             ?trans1;
/*0100*/ IADD3 R50, PT, PT, R6.reuse, 0x122, RZ              ?trans1;
```

patch 目标仍是 `F00`。`results/summaries/canonical/worker-129-paper-method-reproduction/patch_scope_verification.csv` 记录该变体只改 `0x20cd` 一个 byte offset 内的 bits 41..45 子字段，从 `NoYield=1, Stall=1` 改为 `NoYield=0, Stall=1`；`WAIT1` 是工具显示。

## W129 / NoYield=0, Stall=4 变体

来源：`sass/full_disasm/case_b_second_wait4.nvdisasm.txt`

```text
/*00b0*/ CS2R.32 R0, SR_CLOCKLO                              ?WAIT3_END_GROUP;
/*00c0*/ IADD3 R46, PT, PT, R6, 0x120, RZ                    ?WAIT4_END_GROUP ?BATCH_START;
/*00d0*/ CS2R.32 R19, SR_CLOCKLO                             ?trans1;
/*00e0*/ IADD3 R48, PT, PT, R6.reuse, 0x121, RZ              ?trans1;
/*00f0*/ CS2R.32 R17, SR_CLOCKLO                             ?trans1;
/*0100*/ IADD3 R50, PT, PT, R6.reuse, 0x122, RZ              ?trans1;
```

`results/summaries/canonical/worker-129-paper-method-reproduction/patch_scope_verification.csv` 记录该变体只改 `0x20cd` 一个 byte offset 内的 bits 41..45 子字段，从 `NoYield=1, Stall=1` 改为 `NoYield=0, Stall=4`；反汇编显示 `WAIT4`，timeline 观测见 results 中对应 CSV。

## W141 / SMDC04 NoYield=0, Stall=1 matched-ready readout

来源：`sass/full_disasm/smdc04__g0_matched__field01.nvdisasm.txt`

```text
/*00b0*/ CS2R.32 R0, SR_CLOCKLO                              ?WAIT3_END_GROUP;
/*00c0*/ IADD3 R46, PT, PT, R6, 0x120, RZ                    ?WAIT1_END_GROUP ?BATCH_START;
/*00d0*/ CS2R.32 R19, SR_CLOCKLO                             ?trans1;
/*00e0*/ IADD3 R48, PT, PT, R6.reuse, 0x121, RZ              ?trans1;
/*00f0*/ CS2R.32 R17, SR_CLOCKLO                             ?trans1;
/*0100*/ IADD3 R50, PT, PT, R6.reuse, 0x122, RZ              ?trans1;
```

W141 使用与 W129 同类的 I00/F00/I01 形态。`results/summaries/canonical/worker-141-same-method-discriminator-execution/disasm_body_verification.csv` 记录 patch 后 opcode 和忽略 control annotation 的指令主体保持一致。

## W142 / SMDC05 base group NoYield=0, Stall=1

来源：`sass/full_disasm/smdc05_base_group_field01.nvdisasm.txt`

```text
/*00b0*/ CS2R.32 R0, SR_CLOCKLO                              ?WAIT3_END_GROUP;
/*00c0*/ IADD3 R46, PT, PT, R6, 0x120, RZ                    ?WAIT1_END_GROUP ?BATCH_START;
/*00d0*/ CS2R.32 R19, SR_CLOCKLO                             ?trans1;
/*00e0*/ IADD3 R48, PT, PT, R6.reuse, 0x121, RZ              ?trans1;
/*00f0*/ CS2R.32 R17, SR_CLOCKLO                             ?trans1;
/*0100*/ IADD3 R50, PT, PT, R6.reuse, 0x122, RZ              ?trans1;
```

W142 的 base group 形态与 W141 group 形态一致。显式 mask 形态的第一个 CLOCK/filler offset 不同，见 `results/summaries/canonical/worker-142-same-method-controls-execution/source_shape_localization.csv` 和 `patch_target_table.csv`。

## Figure 4(a) raw all-zero caveat

W129 `case_a_all_timeline_zero_raw_probe` 将 CLOCK 和 marker filler timeline slots 的 bits 41..45 都写为 `NoYield=0, Stall=0`，runtime status `pass` 且 patch scope 正确。但 `results/summaries/canonical/worker-129-paper-method-reproduction/disasm_scope_verification.csv` 记录 CUDA 12.8 对 patched IADD3 filler 出现 `missing`，因此此变体没有完整 opcode/body 反汇编闭合。
