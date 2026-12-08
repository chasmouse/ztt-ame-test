# 变异体清单与结论

> 由 `tools/p3_report.py` 从 `mutants/manifest.json` 和 `results/p3/mutants.json` 生成，勿手改。编号即环境变量 `ZTT_MUTANT` 的取值；一个变异体作用在多条指令上时，在每条指令下各出现一行。

共 133 个变异体。结论一栏：状态 / 首次被检出的层 / 用例观察到的现象 / 杀手用例。

## mconv.ew（49 个）

被检出 47 / 存活 2

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 101 | cast_remove | F-CAST | 浮点→浮点（SoftFloat 路径）：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 102 | cast_remove | F-CAST | 整数→整数：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/i64-to-u8sat` |
| 103 | cast_remove | F-CAST / F-ARITH | 浮点→整数：从不进位（一律截断）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 104 | cast_remove | F-CAST / F-ARITH | 浮点→整数：每个不精确值都向远离零的方向进位（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 105 | cast_remove | F-CAST | 饱和整数目的类型：忽略饱和（结果回绕）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 106 | zt_flags（Ztt 特有） | F-FLAG | 饱和整数目的类型：值被钳位，但不置 amexsat.SAT（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 107 | zt_flags（Ztt 特有） | F-FLAG | NaN 或 ±Inf 转整数：不置 NV（与其他指令共用） | 被检出，T2，标志位；`mconv.ew/e4m3-to-i32_rod` |
| 108 | const_perturb | F-CONST | ±Inf 转整数得到 0，而不是溢出值（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 109 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数超出范围：不置 NV（与其他指令共用） | 被检出，T3，标志位；`mconv.ew/boundary_last_element-fp32-to-i32` |
| 110 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数不精确：不置 NX（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 111 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局不进位（>= 变成 >）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 112 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：负数的平局向零（> 变成 >=）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 113 | const_perturb | F-CONST | 浮点→整数 RNE：平局取向奇数而不是偶数（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/fp16-to-u8_rne` |
| 114 | relop_replace | F-RELOP | 浮点→整数 RDN：变成向零截断（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e5m2-to-u4_rdn` |
| 115 | cast_remove | F-CAST | 浮点→整数 ROD：变成截断，而不是 round-to-odd（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 116 | zt_flags（Ztt 特有） | F-FLAG | 浮点→浮点（主机 long double 路径）：signalling NaN 不置 NV（与其他指令共用） | 存活——死代码 |
| 118 | epsilon_modify | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局阈值下移一个单位（余数等于“一半减一”也进位）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-fp16-to-i32` |
| 119 | epsilon_modify | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局阈值下移 2^-40 ulp（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rmm` |
| 121 | relop_replace | F-RELOP | zttRoundIncrement 的 RNE：平局向远离零（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16` |
| 122 | arith_replace | F-ARITH | zttRoundIncrement 的 RDN 表现成 RUP（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rdn` |
| 123 | relop_replace | F-RELOP | zttRoundIncrement 的 RTZ 会进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rtz` |
| 124 | relop_replace | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局取向偶数（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rmm` |
| 125 | const_perturb | F-CONST | zttRoundIncrement 的 RNO 对每个不精确值都进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rno` |
| 126 | cast_remove | F-CAST | SoftFloat 转换一律按 RNE 舍入（忽略目的舍入模式）（与其他指令共用） | 被检出，T1，结果值；`mpack.ew.x/fp32-to-fp16_rdn` |
| 127 | acc_downgrade | F-PREC-ACC | FP64→FP16 经 FP32 双重舍入（BUG-002 的机理）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/near-tie-fp64-to-fp16` |
| 128 | stab_remove | F-STAB | NaN 不规范化：payload 透传（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 129 | zt_flags（Ztt 特有） | F-FLAG | signalling NaN：不置 NV（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 130 | zt_flags（Ztt 特有） | F-FLAG | 每次 SoftFloat 转换都多置 NX（BUG-001 的模式）（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 141 | scale_modify | F-SCALE | packed 操作数按一半的方块数计算（只转换/搬运前一半）（与其他指令共用） | 被检出，T0，结果值；`mpack.ew.x/mpack.ew.x` |
| 142 | launch_config_mutate | F-LAUNCH | wide 类型：寄存器组大小差一（写到邻居寄存器）（与其他指令共用） | 被检出，T1，非预期 trap；`mcolbcast.ew.x/U-mismatch-f64-vs-f32` |
| 143 | mask_boundary | F-BOUND | 删除寄存器组对齐检查（与其他指令共用） | 存活——平台下不可达 |
| 144 | launch_config_mutate | F-LAUNCH | wide 操作数：每组只用第一个寄存器（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 145 | mask_boundary | F-BOUND | 寄存器跨度上界差一（恰好止于最后一个寄存器的操作数被拒绝）（与其他指令共用） | 被检出，T3，非预期 trap；`mmov.a.m/last-register-fp32` |
| 146 | launch_config_mutate | F-LAUNCH | 物理 M 寄存器大小按 len × UDS 计算，而不是 len × len × UDS（wide 或 packed 操作数的元素找错寄存器）（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 161 | layout_assume | F-LAYOUT | M 操作数元素的读、写：位序反转（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 165 | layout_assume | F-LAYOUT | M 操作数元素的读、写：wide 元素的高低半互换（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 460 | index_replace | F-IDX | 源操作数从目的寄存器读，而不是 ms1 | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 461 | launch_config_mutate | F-LAUNCH | 每个寄存器只转换第一个方块 | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 462 | index_replace | F-IDX | 源元素下标在它的 4×4 方块内转置 | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 463 | index_replace | F-IDX | 目的元素下标在它的 4×4 方块内转置 | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 464 | launch_config_mutate | F-LAUNCH | 只写目的的基址寄存器 | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |

## mpack.ew.x（52 个）

被检出 49 / 存活 3

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 101 | cast_remove | F-CAST | 浮点→浮点（SoftFloat 路径）：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 102 | cast_remove | F-CAST | 整数→整数：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/i64-to-u8sat` |
| 103 | cast_remove | F-CAST / F-ARITH | 浮点→整数：从不进位（一律截断）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 104 | cast_remove | F-CAST / F-ARITH | 浮点→整数：每个不精确值都向远离零的方向进位（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 105 | cast_remove | F-CAST | 饱和整数目的类型：忽略饱和（结果回绕）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 106 | zt_flags（Ztt 特有） | F-FLAG | 饱和整数目的类型：值被钳位，但不置 amexsat.SAT（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 107 | zt_flags（Ztt 特有） | F-FLAG | NaN 或 ±Inf 转整数：不置 NV（与其他指令共用） | 被检出，T2，标志位；`mconv.ew/e4m3-to-i32_rod` |
| 108 | const_perturb | F-CONST | ±Inf 转整数得到 0，而不是溢出值（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 109 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数超出范围：不置 NV（与其他指令共用） | 被检出，T3，标志位；`mconv.ew/boundary_last_element-fp32-to-i32` |
| 110 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数不精确：不置 NX（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 111 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局不进位（>= 变成 >）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 112 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：负数的平局向零（> 变成 >=）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 113 | const_perturb | F-CONST | 浮点→整数 RNE：平局取向奇数而不是偶数（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/fp16-to-u8_rne` |
| 114 | relop_replace | F-RELOP | 浮点→整数 RDN：变成向零截断（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e5m2-to-u4_rdn` |
| 115 | cast_remove | F-CAST | 浮点→整数 ROD：变成截断，而不是 round-to-odd（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 116 | zt_flags（Ztt 特有） | F-FLAG | 浮点→浮点（主机 long double 路径）：signalling NaN 不置 NV（与其他指令共用） | 存活——死代码 |
| 118 | epsilon_modify | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局阈值下移一个单位（余数等于“一半减一”也进位）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-fp16-to-i32` |
| 119 | epsilon_modify | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局阈值下移 2^-40 ulp（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rmm` |
| 121 | relop_replace | F-RELOP | zttRoundIncrement 的 RNE：平局向远离零（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16` |
| 122 | arith_replace | F-ARITH | zttRoundIncrement 的 RDN 表现成 RUP（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rdn` |
| 123 | relop_replace | F-RELOP | zttRoundIncrement 的 RTZ 会进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rtz` |
| 124 | relop_replace | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局取向偶数（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rmm` |
| 125 | const_perturb | F-CONST | zttRoundIncrement 的 RNO 对每个不精确值都进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rno` |
| 126 | cast_remove | F-CAST | SoftFloat 转换一律按 RNE 舍入（忽略目的舍入模式）（与其他指令共用） | 被检出，T1，结果值；`mpack.ew.x/fp32-to-fp16_rdn` |
| 127 | acc_downgrade | F-PREC-ACC | FP64→FP16 经 FP32 双重舍入（BUG-002 的机理）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/near-tie-fp64-to-fp16` |
| 128 | stab_remove | F-STAB | NaN 不规范化：payload 透传（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 129 | zt_flags（Ztt 特有） | F-FLAG | signalling NaN：不置 NV（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 130 | zt_flags（Ztt 特有） | F-FLAG | 每次 SoftFloat 转换都多置 NX（BUG-001 的模式）（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 141 | scale_modify | F-SCALE | packed 操作数按一半的方块数计算（只转换/搬运前一半）（与其他指令共用） | 被检出，T0，结果值；`mpack.ew.x/mpack.ew.x` |
| 142 | launch_config_mutate | F-LAUNCH | wide 类型：寄存器组大小差一（写到邻居寄存器）（与其他指令共用） | 被检出，T1，非预期 trap；`mcolbcast.ew.x/U-mismatch-f64-vs-f32` |
| 143 | mask_boundary | F-BOUND | 删除寄存器组对齐检查（与其他指令共用） | 存活——平台下不可达 |
| 144 | launch_config_mutate | F-LAUNCH | wide 操作数：每组只用第一个寄存器（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 145 | mask_boundary | F-BOUND | 寄存器跨度上界差一（恰好止于最后一个寄存器的操作数被拒绝）（与其他指令共用） | 被检出，T3，非预期 trap；`mmov.a.m/last-register-fp32` |
| 146 | launch_config_mutate | F-LAUNCH | 物理 M 寄存器大小按 len × UDS 计算，而不是 len × len × UDS（wide 或 packed 操作数的元素找错寄存器）（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 162 | index_replace | F-IDX | 抽取 M 操作数的方块时转置（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 164 | index_replace | F-IDX | packed 槽位按 slot ^ 1 寻址（读、写两侧）（与其他指令共用） | 被检出，T0，结果值；`mpack.ew.x/mpack.ew.x` |
| 410 | const_perturb | F-CONST / F-BOUND / F-LAUNCH | 槽位索引加一 | 被检出，T0，结果值；`mpack.ew.x/mpack.ew.x` |
| 411 | mask_boundary | F-CONST / F-BOUND / F-LAUNCH | 槽位索引不掩码（越界槽位：写入被悄悄丢弃） | 被检出，T3，结果值；`mpack.ew.x/slot-10-e5m2` |
| 412 | launch_config_mutate | F-CONST / F-BOUND / F-LAUNCH | 写槽位之前先把整个目的寄存器清零 | 被检出，T0，结果值；`mpack.ew.x/mpack.ew.x` |
| 413 | cast_remove | F-CAST | 不转换（原始元素位直接写进槽位） | 被检出，T1，结果值；`mpack.ew.x/fp32-to-bf16` |
| 414 | zt_tuple（Ztt 特有） | F-TUPLE | 接受非 packed 的目的类型 | 被检出，T1，结果值；`mpack.ew.x/U-dest-and-source-unit` |
| 415 | zt_tuple（Ztt 特有） | F-TUPLE | 接受 packed 的源类型 | 被检出，T2，结果值；`mpack.ew.x/U-source-packed` |
| 416 | zt_tuple（Ztt 特有） | F-TUPLE / F-ORDER | 接受浮点↔整数打包 | 存活——规范允许的实现选择 |
| 417 | zt_report_order（Ztt 特有） | F-TUPLE / F-ORDER | 不支持的元组抛 Illegal Instruction，而不是置 UN | 被检出，T1，非预期 trap；`mpack.ew.x/U-dest-and-source-unit` |

## munpack.ew.x（54 个）

被检出 51 / 存活 3

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 101 | cast_remove | F-CAST | 浮点→浮点（SoftFloat 路径）：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 102 | cast_remove | F-CAST | 整数→整数：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/i64-to-u8sat` |
| 103 | cast_remove | F-CAST / F-ARITH | 浮点→整数：从不进位（一律截断）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 104 | cast_remove | F-CAST / F-ARITH | 浮点→整数：每个不精确值都向远离零的方向进位（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 105 | cast_remove | F-CAST | 饱和整数目的类型：忽略饱和（结果回绕）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 106 | zt_flags（Ztt 特有） | F-FLAG | 饱和整数目的类型：值被钳位，但不置 amexsat.SAT（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 107 | zt_flags（Ztt 特有） | F-FLAG | NaN 或 ±Inf 转整数：不置 NV（与其他指令共用） | 被检出，T2，标志位；`mconv.ew/e4m3-to-i32_rod` |
| 108 | const_perturb | F-CONST | ±Inf 转整数得到 0，而不是溢出值（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 109 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数超出范围：不置 NV（与其他指令共用） | 被检出，T3，标志位；`mconv.ew/boundary_last_element-fp32-to-i32` |
| 110 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数不精确：不置 NX（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 111 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局不进位（>= 变成 >）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 112 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：负数的平局向零（> 变成 >=）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 113 | const_perturb | F-CONST | 浮点→整数 RNE：平局取向奇数而不是偶数（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/fp16-to-u8_rne` |
| 114 | relop_replace | F-RELOP | 浮点→整数 RDN：变成向零截断（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e5m2-to-u4_rdn` |
| 115 | cast_remove | F-CAST | 浮点→整数 ROD：变成截断，而不是 round-to-odd（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 116 | zt_flags（Ztt 特有） | F-FLAG | 浮点→浮点（主机 long double 路径）：signalling NaN 不置 NV（与其他指令共用） | 存活——死代码 |
| 118 | epsilon_modify | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局阈值下移一个单位（余数等于“一半减一”也进位）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-fp16-to-i32` |
| 119 | epsilon_modify | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局阈值下移 2^-40 ulp（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rmm` |
| 121 | relop_replace | F-RELOP | zttRoundIncrement 的 RNE：平局向远离零（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16` |
| 122 | arith_replace | F-ARITH | zttRoundIncrement 的 RDN 表现成 RUP（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rdn` |
| 123 | relop_replace | F-RELOP | zttRoundIncrement 的 RTZ 会进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rtz` |
| 124 | relop_replace | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局取向偶数（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rmm` |
| 125 | const_perturb | F-CONST | zttRoundIncrement 的 RNO 对每个不精确值都进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rno` |
| 126 | cast_remove | F-CAST | SoftFloat 转换一律按 RNE 舍入（忽略目的舍入模式）（与其他指令共用） | 被检出，T1，结果值；`mpack.ew.x/fp32-to-fp16_rdn` |
| 127 | acc_downgrade | F-PREC-ACC | FP64→FP16 经 FP32 双重舍入（BUG-002 的机理）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/near-tie-fp64-to-fp16` |
| 128 | stab_remove | F-STAB | NaN 不规范化：payload 透传（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 129 | zt_flags（Ztt 特有） | F-FLAG | signalling NaN：不置 NV（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 130 | zt_flags（Ztt 特有） | F-FLAG | 每次 SoftFloat 转换都多置 NX（BUG-001 的模式）（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 141 | scale_modify | F-SCALE | packed 操作数按一半的方块数计算（只转换/搬运前一半）（与其他指令共用） | 被检出，T0，结果值；`mpack.ew.x/mpack.ew.x` |
| 142 | launch_config_mutate | F-LAUNCH | wide 类型：寄存器组大小差一（写到邻居寄存器）（与其他指令共用） | 被检出，T1，非预期 trap；`mcolbcast.ew.x/U-mismatch-f64-vs-f32` |
| 143 | mask_boundary | F-BOUND | 删除寄存器组对齐检查（与其他指令共用） | 存活——平台下不可达 |
| 144 | launch_config_mutate | F-LAUNCH | wide 操作数：每组只用第一个寄存器（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 145 | mask_boundary | F-BOUND | 寄存器跨度上界差一（恰好止于最后一个寄存器的操作数被拒绝）（与其他指令共用） | 被检出，T3，非预期 trap；`mmov.a.m/last-register-fp32` |
| 146 | launch_config_mutate | F-LAUNCH | 物理 M 寄存器大小按 len × UDS 计算，而不是 len × len × UDS（wide 或 packed 操作数的元素找错寄存器）（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 152 | launch_config_mutate | F-LAUNCH / F-IDX | 提交时只写基址寄存器（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 153 | launch_config_mutate | F-LAUNCH / F-IDX | 提交时寄存器整体下移一位（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 161 | layout_assume | F-LAYOUT | M 操作数元素的读、写：位序反转（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 164 | index_replace | F-IDX | packed 槽位按 slot ^ 1 寻址（读、写两侧）（与其他指令共用） | 被检出，T0，结果值；`mpack.ew.x/mpack.ew.x` |
| 165 | layout_assume | F-LAYOUT | M 操作数元素的读、写：wide 元素的高低半互换（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 420 | const_perturb | F-CONST / F-BOUND | 槽位索引加一 | 被检出，T0，结果值；`munpack.ew.x/munpack.ew.x` |
| 421 | mask_boundary | F-CONST / F-BOUND | 槽位索引不掩码（越界槽位：读出零） | 被检出，T0，结果值；`munpack.ew.x/munpack.ew.x.2` |
| 422 | cast_remove | F-CAST | 不转换（直接拷贝原始元素位） | 被检出，T1，结果值；`munpack.ew.x/bf16-to-fp32` |
| 423 | zt_tuple（Ztt 特有） | F-TUPLE | 接受非 packed 的源类型 | 被检出，T1，结果值；`munpack.ew.x/U-dest-and-source-unit` |
| 424 | zt_tuple（Ztt 特有） | F-TUPLE | 接受 packed 的目的类型 | 被检出，T2，结果值；`munpack.ew.x/U-dest-packed` |
| 425 | zt_tuple（Ztt 特有） | F-TUPLE / F-ORDER | 接受浮点↔整数解包 | 存活——规范允许的实现选择 |
| 426 | zt_report_order（Ztt 特有） | F-TUPLE / F-ORDER | 不支持的元组抛 Illegal Instruction，而不是置 UN | 被检出，T1，非预期 trap；`munpack.ew.x/U-dest-and-source-unit` |

## mmov.m.m（18 个）

被检出 17 / 存活 1

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 126 | cast_remove | F-CAST | SoftFloat 转换一律按 RNE 舍入（忽略目的舍入模式）（与其他指令共用） | 被检出，T1，结果值；`mpack.ew.x/fp32-to-fp16_rdn` |
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 141 | scale_modify | F-SCALE | packed 操作数按一半的方块数计算（只转换/搬运前一半）（与其他指令共用） | 被检出，T0，结果值；`mpack.ew.x/mpack.ew.x` |
| 142 | launch_config_mutate | F-LAUNCH | wide 类型：寄存器组大小差一（写到邻居寄存器）（与其他指令共用） | 被检出，T1，非预期 trap；`mcolbcast.ew.x/U-mismatch-f64-vs-f32` |
| 143 | mask_boundary | F-BOUND | 删除寄存器组对齐检查（与其他指令共用） | 存活——平台下不可达 |
| 144 | launch_config_mutate | F-LAUNCH | wide 操作数：每组只用第一个寄存器（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 145 | mask_boundary | F-BOUND | 寄存器跨度上界差一（恰好止于最后一个寄存器的操作数被拒绝）（与其他指令共用） | 被检出，T3，非预期 trap；`mmov.a.m/last-register-fp32` |
| 146 | launch_config_mutate | F-LAUNCH | 物理 M 寄存器大小按 len × UDS 计算，而不是 len × len × UDS（wide 或 packed 操作数的元素找错寄存器）（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 440 | zt_tuple（Ztt 特有） | F-TUPLE | 接受数据类型不一致 | 被检出，T1，结果值；`mmov.m.m/U-f32-vs-i32` |
| 441 | launch_config_mutate | F-LAUNCH | 只拷贝基址寄存器 | 被检出，T1，结果值；`mmov.m.m/fp64` |
| 442 | index_replace | F-IDX | 其余每个目的寄存器都拷贝基址寄存器的内容 | 被检出，T1，结果值；`mmov.m.m/fp64` |

## mmov.m.a（21 个）

被检出 19 / 存活 2

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 141 | scale_modify | F-SCALE | packed 操作数按一半的方块数计算（只转换/搬运前一半）（与其他指令共用） | 被检出，T0，结果值；`mpack.ew.x/mpack.ew.x` |
| 142 | launch_config_mutate | F-LAUNCH | wide 类型：寄存器组大小差一（写到邻居寄存器）（与其他指令共用） | 被检出，T1，非预期 trap；`mcolbcast.ew.x/U-mismatch-f64-vs-f32` |
| 143 | mask_boundary | F-BOUND | 删除寄存器组对齐检查（与其他指令共用） | 存活——平台下不可达 |
| 144 | launch_config_mutate | F-LAUNCH | wide 操作数：每组只用第一个寄存器（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 145 | mask_boundary | F-BOUND | 寄存器跨度上界差一（恰好止于最后一个寄存器的操作数被拒绝）（与其他指令共用） | 被检出，T3，非预期 trap；`mmov.a.m/last-register-fp32` |
| 146 | launch_config_mutate | F-LAUNCH | 物理 M 寄存器大小按 len × UDS 计算，而不是 len × len × UDS（wide 或 packed 操作数的元素找错寄存器）（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 161 | layout_assume | F-LAYOUT | M 操作数元素的读、写：位序反转（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 165 | layout_assume | F-LAYOUT | M 操作数元素的读、写：wide 元素的高低半互换（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 430 | index_replace | F-IDX | 累加器按逆序打包 | 被检出，T1，结果值；`mmov.m.a/bf16` |
| 431 | launch_config_mutate | F-LAUNCH | 只搬第一个累加器 | 被检出，T1，结果值；`mmov.m.a/bf16` |
| 432 | relop_replace | F-RELOP | 累加器跨度检查差一（恰好装满的被拒绝） | 被检出，T1，非预期 trap；`mmov.m.a/e4m3_rdn` |
| 433 | zt_tuple（Ztt 特有） | F-TUPLE | 接受数据类型不一致 | 被检出，T1，结果值；`mmov.m.a/U-f32-vs-i32` |
| 434 | zt_tuple（Ztt 特有） | F-TUPLE | pack_factor > 4 个累加器不再判为不支持 | 存活——平台下不可达 |

## mmov.a.m（20 个）

被检出 19 / 存活 1

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 141 | scale_modify | F-SCALE | packed 操作数按一半的方块数计算（只转换/搬运前一半）（与其他指令共用） | 被检出，T0，结果值；`mpack.ew.x/mpack.ew.x` |
| 142 | launch_config_mutate | F-LAUNCH | wide 类型：寄存器组大小差一（写到邻居寄存器）（与其他指令共用） | 被检出，T1，非预期 trap；`mcolbcast.ew.x/U-mismatch-f64-vs-f32` |
| 143 | mask_boundary | F-BOUND | 删除寄存器组对齐检查（与其他指令共用） | 存活——平台下不可达 |
| 144 | launch_config_mutate | F-LAUNCH | wide 操作数：每组只用第一个寄存器（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 145 | mask_boundary | F-BOUND | 寄存器跨度上界差一（恰好止于最后一个寄存器的操作数被拒绝）（与其他指令共用） | 被检出，T3，非预期 trap；`mmov.a.m/last-register-fp32` |
| 146 | launch_config_mutate | F-LAUNCH | 物理 M 寄存器大小按 len × UDS 计算，而不是 len × len × UDS（wide 或 packed 操作数的元素找错寄存器）（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 161 | layout_assume | F-LAYOUT | M 操作数元素的读、写：位序反转（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 165 | layout_assume | F-LAYOUT | M 操作数元素的读、写：wide 元素的高低半互换（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 436 | launch_config_mutate | F-LAUNCH | 只搬第一个方块 | 被检出，T1，结果值；`mmov.a.m/U-fp16-vs-bf16` |
| 437 | zt_tuple（Ztt 特有） | F-TUPLE | 接受数据类型不一致 | 被检出，T1，结果值；`mmov.a.m/U-f32-vs-i32` |
| 438 | zt_tuple（Ztt 特有） | F-TUPLE | pack_factor > 4 个累加器不再判为不支持 | 被检出，T1，非预期 trap；`mmov.a.m/i4` |
| 439 | index_replace | F-IDX | 方块按逆序写进累加器 | 被检出，T1，结果值；`mmov.a.m/U-fp16-vs-bf16` |

## mcolbcast.ew.x（26 个）

被检出 25 / 存活 1

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 141 | scale_modify | F-SCALE | packed 操作数按一半的方块数计算（只转换/搬运前一半）（与其他指令共用） | 被检出，T0，结果值；`mpack.ew.x/mpack.ew.x` |
| 142 | launch_config_mutate | F-LAUNCH | wide 类型：寄存器组大小差一（写到邻居寄存器）（与其他指令共用） | 被检出，T1，非预期 trap；`mcolbcast.ew.x/U-mismatch-f64-vs-f32` |
| 143 | mask_boundary | F-BOUND | 删除寄存器组对齐检查（与其他指令共用） | 存活——平台下不可达 |
| 144 | launch_config_mutate | F-LAUNCH | wide 操作数：每组只用第一个寄存器（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 145 | mask_boundary | F-BOUND | 寄存器跨度上界差一（恰好止于最后一个寄存器的操作数被拒绝）（与其他指令共用） | 被检出，T3，非预期 trap；`mmov.a.m/last-register-fp32` |
| 146 | launch_config_mutate | F-LAUNCH | 物理 M 寄存器大小按 len × UDS 计算，而不是 len × len × UDS（wide 或 packed 操作数的元素找错寄存器）（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 152 | launch_config_mutate | F-LAUNCH / F-IDX | 提交时只写基址寄存器（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 153 | launch_config_mutate | F-LAUNCH / F-IDX | 提交时寄存器整体下移一位（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 161 | layout_assume | F-LAYOUT | M 操作数元素的读、写：位序反转（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 162 | index_replace | F-IDX | 抽取 M 操作数的方块时转置（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 163 | index_replace | F-IDX | 写回结果方块时转置（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 165 | layout_assume | F-LAYOUT | M 操作数元素的读、写：wide 元素的高低半互换（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 500 | index_replace | F-IDX / F-BCAST | 列下标加一 | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 501 | broadcast_unsafe | F-IDX / F-BCAST | 退化成拷贝，而不是列广播 | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 504 | relop_replace | F-RELOP | 下标 == N 被接受，而不抛 Illegal Instruction（与其他指令共用） | 被检出，T3，应 trap 未 trap；`mcolbcast.ew.x/index-100000004` |
| 505 | mask_boundary | F-BOUND | 下标只取低两位（越界下标永远发现不了）（与其他指令共用） | 被检出，T0，应 trap 未 trap；`mcolbcast.ew.x/mcolbcast.ew.x.trap` |
| 506 | zt_tuple（Ztt 特有） | F-TUPLE | 接受 packed 类型（与其他指令共用） | 被检出，T1，非预期 trap；`mcolbcast.ew.x/U-bf16` |
| 507 | zt_tuple（Ztt 特有） | F-TUPLE | 接受描述符不一致（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/U-mismatch-f64-vs-f32` |

## mrowbcast.ew.x（26 个）

被检出 25 / 存活 1

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 141 | scale_modify | F-SCALE | packed 操作数按一半的方块数计算（只转换/搬运前一半）（与其他指令共用） | 被检出，T0，结果值；`mpack.ew.x/mpack.ew.x` |
| 142 | launch_config_mutate | F-LAUNCH | wide 类型：寄存器组大小差一（写到邻居寄存器）（与其他指令共用） | 被检出，T1，非预期 trap；`mcolbcast.ew.x/U-mismatch-f64-vs-f32` |
| 143 | mask_boundary | F-BOUND | 删除寄存器组对齐检查（与其他指令共用） | 存活——平台下不可达 |
| 144 | launch_config_mutate | F-LAUNCH | wide 操作数：每组只用第一个寄存器（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 145 | mask_boundary | F-BOUND | 寄存器跨度上界差一（恰好止于最后一个寄存器的操作数被拒绝）（与其他指令共用） | 被检出，T3，非预期 trap；`mmov.a.m/last-register-fp32` |
| 146 | launch_config_mutate | F-LAUNCH | 物理 M 寄存器大小按 len × UDS 计算，而不是 len × len × UDS（wide 或 packed 操作数的元素找错寄存器）（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 152 | launch_config_mutate | F-LAUNCH / F-IDX | 提交时只写基址寄存器（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 153 | launch_config_mutate | F-LAUNCH / F-IDX | 提交时寄存器整体下移一位（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/fp64` |
| 161 | layout_assume | F-LAYOUT | M 操作数元素的读、写：位序反转（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 162 | index_replace | F-IDX | 抽取 M 操作数的方块时转置（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 163 | index_replace | F-IDX | 写回结果方块时转置（与其他指令共用） | 被检出，T0，结果值；`mcolbcast.ew.x/mcolbcast.ew.x` |
| 165 | layout_assume | F-LAYOUT | M 操作数元素的读、写：wide 元素的高低半互换（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 502 | index_replace | F-IDX / F-BCAST | 行下标加一 | 被检出，T0，结果值；`mrowbcast.ew.x/mrowbcast.ew.x` |
| 503 | broadcast_unsafe | F-IDX / F-BCAST | 退化成拷贝，而不是行广播 | 被检出，T0，结果值；`mrowbcast.ew.x/mrowbcast.ew.x` |
| 504 | relop_replace | F-RELOP | 下标 == N 被接受，而不抛 Illegal Instruction（与其他指令共用） | 被检出，T3，应 trap 未 trap；`mcolbcast.ew.x/index-100000004` |
| 505 | mask_boundary | F-BOUND | 下标只取低两位（越界下标永远发现不了）（与其他指令共用） | 被检出，T0，应 trap 未 trap；`mcolbcast.ew.x/mcolbcast.ew.x.trap` |
| 506 | zt_tuple（Ztt 特有） | F-TUPLE | 接受 packed 类型（与其他指令共用） | 被检出，T1，非预期 trap；`mcolbcast.ew.x/U-bf16` |
| 507 | zt_tuple（Ztt 特有） | F-TUPLE | 接受描述符不一致（与其他指令共用） | 被检出，T1，结果值；`mcolbcast.ew.x/U-mismatch-f64-vs-f32` |

## mfrintm.ew（39 个）

被检出 37 / 存活 2

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 101 | cast_remove | F-CAST | 浮点→浮点（SoftFloat 路径）：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 102 | cast_remove | F-CAST | 整数→整数：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/i64-to-u8sat` |
| 103 | cast_remove | F-CAST / F-ARITH | 浮点→整数：从不进位（一律截断）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 104 | cast_remove | F-CAST / F-ARITH | 浮点→整数：每个不精确值都向远离零的方向进位（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 105 | cast_remove | F-CAST | 饱和整数目的类型：忽略饱和（结果回绕）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 106 | zt_flags（Ztt 特有） | F-FLAG | 饱和整数目的类型：值被钳位，但不置 amexsat.SAT（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 107 | zt_flags（Ztt 特有） | F-FLAG | NaN 或 ±Inf 转整数：不置 NV（与其他指令共用） | 被检出，T2，标志位；`mconv.ew/e4m3-to-i32_rod` |
| 108 | const_perturb | F-CONST | ±Inf 转整数得到 0，而不是溢出值（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 109 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数超出范围：不置 NV（与其他指令共用） | 被检出，T3，标志位；`mconv.ew/boundary_last_element-fp32-to-i32` |
| 110 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数不精确：不置 NX（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 111 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局不进位（>= 变成 >）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 112 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：负数的平局向零（> 变成 >=）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 113 | const_perturb | F-CONST | 浮点→整数 RNE：平局取向奇数而不是偶数（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/fp16-to-u8_rne` |
| 114 | relop_replace | F-RELOP | 浮点→整数 RDN：变成向零截断（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e5m2-to-u4_rdn` |
| 115 | cast_remove | F-CAST | 浮点→整数 ROD：变成截断，而不是 round-to-odd（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 116 | zt_flags（Ztt 特有） | F-FLAG | 浮点→浮点（主机 long double 路径）：signalling NaN 不置 NV（与其他指令共用） | 存活——死代码 |
| 118 | epsilon_modify | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局阈值下移一个单位（余数等于“一半减一”也进位）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-fp16-to-i32` |
| 119 | epsilon_modify | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局阈值下移 2^-40 ulp（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rmm` |
| 121 | relop_replace | F-RELOP | zttRoundIncrement 的 RNE：平局向远离零（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16` |
| 122 | arith_replace | F-ARITH | zttRoundIncrement 的 RDN 表现成 RUP（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rdn` |
| 123 | relop_replace | F-RELOP | zttRoundIncrement 的 RTZ 会进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rtz` |
| 124 | relop_replace | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局取向偶数（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rmm` |
| 125 | const_perturb | F-CONST | zttRoundIncrement 的 RNO 对每个不精确值都进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rno` |
| 126 | cast_remove | F-CAST | SoftFloat 转换一律按 RNE 舍入（忽略目的舍入模式）（与其他指令共用） | 被检出，T1，结果值；`mpack.ew.x/fp32-to-fp16_rdn` |
| 127 | acc_downgrade | F-PREC-ACC | FP64→FP16 经 FP32 双重舍入（BUG-002 的机理）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/near-tie-fp64-to-fp16` |
| 128 | stab_remove | F-STAB | NaN 不规范化：payload 透传（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 129 | zt_flags（Ztt 特有） | F-FLAG | signalling NaN：不置 NV（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 130 | zt_flags（Ztt 特有） | F-FLAG | 每次 SoftFloat 转换都多置 NX（BUG-001 的模式）（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 481 | arith_replace | F-ARITH | mfrintm 改成向上取整 | 被检出，T0，结果值；`mfrintm.ew/mfrintm.ew` |
| 485 | stab_remove | F-STAB | 不取整（输入直接透传）（与其他指令共用） | 被检出，T0，结果值；`mfrintm.ew/mfrintm.ew` |
| 486 | arith_replace | F-ARITH | 主机 long double 路径：floor 换成 ceil | 存活——死代码 |

## mfrintn.ew（39 个）

被检出 37 / 存活 2

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 101 | cast_remove | F-CAST | 浮点→浮点（SoftFloat 路径）：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 102 | cast_remove | F-CAST | 整数→整数：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/i64-to-u8sat` |
| 103 | cast_remove | F-CAST / F-ARITH | 浮点→整数：从不进位（一律截断）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 104 | cast_remove | F-CAST / F-ARITH | 浮点→整数：每个不精确值都向远离零的方向进位（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 105 | cast_remove | F-CAST | 饱和整数目的类型：忽略饱和（结果回绕）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 106 | zt_flags（Ztt 特有） | F-FLAG | 饱和整数目的类型：值被钳位，但不置 amexsat.SAT（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 107 | zt_flags（Ztt 特有） | F-FLAG | NaN 或 ±Inf 转整数：不置 NV（与其他指令共用） | 被检出，T2，标志位；`mconv.ew/e4m3-to-i32_rod` |
| 108 | const_perturb | F-CONST | ±Inf 转整数得到 0，而不是溢出值（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 109 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数超出范围：不置 NV（与其他指令共用） | 被检出，T3，标志位；`mconv.ew/boundary_last_element-fp32-to-i32` |
| 110 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数不精确：不置 NX（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 111 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局不进位（>= 变成 >）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 112 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：负数的平局向零（> 变成 >=）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 113 | const_perturb | F-CONST | 浮点→整数 RNE：平局取向奇数而不是偶数（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/fp16-to-u8_rne` |
| 114 | relop_replace | F-RELOP | 浮点→整数 RDN：变成向零截断（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e5m2-to-u4_rdn` |
| 115 | cast_remove | F-CAST | 浮点→整数 ROD：变成截断，而不是 round-to-odd（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 116 | zt_flags（Ztt 特有） | F-FLAG | 浮点→浮点（主机 long double 路径）：signalling NaN 不置 NV（与其他指令共用） | 存活——死代码 |
| 118 | epsilon_modify | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局阈值下移一个单位（余数等于“一半减一”也进位）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-fp16-to-i32` |
| 119 | epsilon_modify | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局阈值下移 2^-40 ulp（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rmm` |
| 121 | relop_replace | F-RELOP | zttRoundIncrement 的 RNE：平局向远离零（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16` |
| 122 | arith_replace | F-ARITH | zttRoundIncrement 的 RDN 表现成 RUP（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rdn` |
| 123 | relop_replace | F-RELOP | zttRoundIncrement 的 RTZ 会进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rtz` |
| 124 | relop_replace | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局取向偶数（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rmm` |
| 125 | const_perturb | F-CONST | zttRoundIncrement 的 RNO 对每个不精确值都进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rno` |
| 126 | cast_remove | F-CAST | SoftFloat 转换一律按 RNE 舍入（忽略目的舍入模式）（与其他指令共用） | 被检出，T1，结果值；`mpack.ew.x/fp32-to-fp16_rdn` |
| 127 | acc_downgrade | F-PREC-ACC | FP64→FP16 经 FP32 双重舍入（BUG-002 的机理）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/near-tie-fp64-to-fp16` |
| 128 | stab_remove | F-STAB | NaN 不规范化：payload 透传（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 129 | zt_flags（Ztt 特有） | F-FLAG | signalling NaN：不置 NV（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 130 | zt_flags（Ztt 特有） | F-FLAG | 每次 SoftFloat 转换都多置 NX（BUG-001 的模式）（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 484 | arith_replace | F-ARITH | mfrintn 改成向 −∞ 取整 | 被检出，T0，结果值；`mfrintn.ew/mfrintn.ew` |
| 485 | stab_remove | F-STAB | 不取整（输入直接透传）（与其他指令共用） | 被检出，T0，结果值；`mfrintm.ew/mfrintm.ew` |
| 487 | arith_replace | F-ARITH | 主机 long double 路径：nearbyint 换成 floor | 存活——死代码 |

## mfrintp.ew（39 个）

被检出 37 / 存活 2

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 101 | cast_remove | F-CAST | 浮点→浮点（SoftFloat 路径）：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 102 | cast_remove | F-CAST | 整数→整数：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/i64-to-u8sat` |
| 103 | cast_remove | F-CAST / F-ARITH | 浮点→整数：从不进位（一律截断）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 104 | cast_remove | F-CAST / F-ARITH | 浮点→整数：每个不精确值都向远离零的方向进位（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 105 | cast_remove | F-CAST | 饱和整数目的类型：忽略饱和（结果回绕）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 106 | zt_flags（Ztt 特有） | F-FLAG | 饱和整数目的类型：值被钳位，但不置 amexsat.SAT（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 107 | zt_flags（Ztt 特有） | F-FLAG | NaN 或 ±Inf 转整数：不置 NV（与其他指令共用） | 被检出，T2，标志位；`mconv.ew/e4m3-to-i32_rod` |
| 108 | const_perturb | F-CONST | ±Inf 转整数得到 0，而不是溢出值（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 109 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数超出范围：不置 NV（与其他指令共用） | 被检出，T3，标志位；`mconv.ew/boundary_last_element-fp32-to-i32` |
| 110 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数不精确：不置 NX（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 111 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局不进位（>= 变成 >）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 112 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：负数的平局向零（> 变成 >=）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 113 | const_perturb | F-CONST | 浮点→整数 RNE：平局取向奇数而不是偶数（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/fp16-to-u8_rne` |
| 114 | relop_replace | F-RELOP | 浮点→整数 RDN：变成向零截断（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e5m2-to-u4_rdn` |
| 115 | cast_remove | F-CAST | 浮点→整数 ROD：变成截断，而不是 round-to-odd（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 116 | zt_flags（Ztt 特有） | F-FLAG | 浮点→浮点（主机 long double 路径）：signalling NaN 不置 NV（与其他指令共用） | 存活——死代码 |
| 118 | epsilon_modify | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局阈值下移一个单位（余数等于“一半减一”也进位）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-fp16-to-i32` |
| 119 | epsilon_modify | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局阈值下移 2^-40 ulp（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rmm` |
| 121 | relop_replace | F-RELOP | zttRoundIncrement 的 RNE：平局向远离零（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16` |
| 122 | arith_replace | F-ARITH | zttRoundIncrement 的 RDN 表现成 RUP（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rdn` |
| 123 | relop_replace | F-RELOP | zttRoundIncrement 的 RTZ 会进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rtz` |
| 124 | relop_replace | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局取向偶数（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rmm` |
| 125 | const_perturb | F-CONST | zttRoundIncrement 的 RNO 对每个不精确值都进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rno` |
| 126 | cast_remove | F-CAST | SoftFloat 转换一律按 RNE 舍入（忽略目的舍入模式）（与其他指令共用） | 被检出，T1，结果值；`mpack.ew.x/fp32-to-fp16_rdn` |
| 127 | acc_downgrade | F-PREC-ACC | FP64→FP16 经 FP32 双重舍入（BUG-002 的机理）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/near-tie-fp64-to-fp16` |
| 128 | stab_remove | F-STAB | NaN 不规范化：payload 透传（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 129 | zt_flags（Ztt 特有） | F-FLAG | signalling NaN：不置 NV（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 130 | zt_flags（Ztt 特有） | F-FLAG | 每次 SoftFloat 转换都多置 NX（BUG-001 的模式）（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 482 | arith_replace | F-ARITH | mfrintp 改成向下取整 | 被检出，T0，结果值；`mfrintp.ew/mfrintp.ew` |
| 485 | stab_remove | F-STAB | 不取整（输入直接透传）（与其他指令共用） | 被检出，T0，结果值；`mfrintm.ew/mfrintm.ew` |
| 488 | arith_replace | F-ARITH | 主机 long double 路径：ceil 换成 floor | 存活——死代码 |

## mfrintz.ew（39 个）

被检出 37 / 存活 2

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 101 | cast_remove | F-CAST | 浮点→浮点（SoftFloat 路径）：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 102 | cast_remove | F-CAST | 整数→整数：不转换，直接拷贝原始位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/i64-to-u8sat` |
| 103 | cast_remove | F-CAST / F-ARITH | 浮点→整数：从不进位（一律截断）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 104 | cast_remove | F-CAST / F-ARITH | 浮点→整数：每个不精确值都向远离零的方向进位（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 105 | cast_remove | F-CAST | 饱和整数目的类型：忽略饱和（结果回绕）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 106 | zt_flags（Ztt 特有） | F-FLAG | 饱和整数目的类型：值被钳位，但不置 amexsat.SAT（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 107 | zt_flags（Ztt 特有） | F-FLAG | NaN 或 ±Inf 转整数：不置 NV（与其他指令共用） | 被检出，T2，标志位；`mconv.ew/e4m3-to-i32_rod` |
| 108 | const_perturb | F-CONST | ±Inf 转整数得到 0，而不是溢出值（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 109 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数超出范围：不置 NV（与其他指令共用） | 被检出，T3，标志位；`mconv.ew/boundary_last_element-fp32-to-i32` |
| 110 | zt_flags（Ztt 特有） | F-FLAG | 浮点→整数不精确：不置 NX（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-i64sat_rod` |
| 111 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局不进位（>= 变成 >）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew` |
| 112 | relop_replace | F-RELOP / F-EPS | 浮点→整数 RNU：负数的平局向零（> 变成 >=）（与其他指令共用） | 被检出，T0，结果值；`mconv.ew/mconv.ew.2` |
| 113 | const_perturb | F-CONST | 浮点→整数 RNE：平局取向奇数而不是偶数（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/fp16-to-u8_rne` |
| 114 | relop_replace | F-RELOP | 浮点→整数 RDN：变成向零截断（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e5m2-to-u4_rdn` |
| 115 | cast_remove | F-CAST | 浮点→整数 ROD：变成截断，而不是 round-to-odd（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 116 | zt_flags（Ztt 特有） | F-FLAG | 浮点→浮点（主机 long double 路径）：signalling NaN 不置 NV（与其他指令共用） | 存活——死代码 |
| 118 | epsilon_modify | F-RELOP / F-EPS | 浮点→整数 RNU：正数的平局阈值下移一个单位（余数等于“一半减一”也进位）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-fp16-to-i32` |
| 119 | epsilon_modify | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局阈值下移 2^-40 ulp（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rmm` |
| 121 | relop_replace | F-RELOP | zttRoundIncrement 的 RNE：平局向远离零（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16` |
| 122 | arith_replace | F-ARITH | zttRoundIncrement 的 RDN 表现成 RUP（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp32_rdn` |
| 123 | relop_replace | F-RELOP | zttRoundIncrement 的 RTZ 会进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rtz` |
| 124 | relop_replace | F-RELOP / F-EPS | zttRoundIncrement 的 RMM：平局取向偶数（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rmm` |
| 125 | const_perturb | F-CONST | zttRoundIncrement 的 RNO 对每个不精确值都进位（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/ties-i128-to-fp16_rno` |
| 126 | cast_remove | F-CAST | SoftFloat 转换一律按 RNE 舍入（忽略目的舍入模式）（与其他指令共用） | 被检出，T1，结果值；`mpack.ew.x/fp32-to-fp16_rdn` |
| 127 | acc_downgrade | F-PREC-ACC | FP64→FP16 经 FP32 双重舍入（BUG-002 的机理）（与其他指令共用） | 被检出，T3，结果值；`mconv.ew/near-tie-fp64-to-fp16` |
| 128 | stab_remove | F-STAB | NaN 不规范化：payload 透传（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-bf16` |
| 129 | zt_flags（Ztt 特有） | F-FLAG | signalling NaN：不置 NV（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 130 | zt_flags（Ztt 特有） | F-FLAG | 每次 SoftFloat 转换都多置 NX（BUG-001 的模式）（与其他指令共用） | 被检出，T1，标志位；`mconv.ew/bf16-to-bf16` |
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 483 | arith_replace | F-ARITH | mfrintz 改成就近取整 | 被检出，T0，结果值；`mfrintz.ew/mfrintz.ew` |
| 485 | stab_remove | F-STAB | 不取整（输入直接透传）（与其他指令共用） | 被检出，T0，结果值；`mfrintm.ew/mfrintm.ew` |
| 489 | arith_replace | F-ARITH | 主机 long double 路径：trunc 换成 floor | 存活——死代码 |

## mmove8.m.x（12 个）

被检出 12

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 520 | mask_boundary | F-BOUND | mmove8.m.x：位置取模差一（最后一个元素取不到） | 被检出，T3，结果值；`mmove8.m.x/boundary_last_element-pos63-value-55` |
| 524 | index_replace | F-IDX | mmove8.m.x：元素下标与邻居互换（列号的第 0 位翻转） | 被检出，T0，结果值；`mmove8.m.x/mmove8.m.x` |
| 528 | layout_assume | F-LAYOUT | mmove8.m.x：被搬元素的位序反转 | 被检出，T0，结果值；`mmove8.m.x/mmove8.m.x` |
| 532 | launch_config_mutate | F-LAUNCH | mmove8.m.x：只搬元素的低半部位 | 被检出，T0，结果值；`mmove8.m.x/mmove8.m.x` |

## mmove16.m.x（12 个）

被检出 12

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 521 | mask_boundary | F-BOUND | mmove16.m.x：位置取模差一（最后一个元素取不到） | 被检出，T3，结果值；`mmove16.m.x/boundary_last_element-pos31-value-55` |
| 525 | index_replace | F-IDX | mmove16.m.x：元素下标与邻居互换（列号的第 0 位翻转） | 被检出，T0，结果值；`mmove16.m.x/mmove16.m.x` |
| 529 | layout_assume | F-LAYOUT | mmove16.m.x：被搬元素的位序反转 | 被检出，T0，结果值；`mmove16.m.x/mmove16.m.x` |
| 533 | launch_config_mutate | F-LAUNCH | mmove16.m.x：只搬元素的低半部位 | 被检出，T0，结果值；`mmove16.m.x/mmove16.m.x` |

## mmove32.m.x（12 个）

被检出 12

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 522 | mask_boundary | F-BOUND | mmove32.m.x：位置取模差一（最后一个元素取不到） | 被检出，T3，结果值；`mmove32.m.x/boundary_last_element-pos15-value-55` |
| 526 | index_replace | F-IDX | mmove32.m.x：元素下标与邻居互换（列号的第 0 位翻转） | 被检出，T0，结果值；`mmove32.m.x/mmove32.m.x` |
| 530 | layout_assume | F-LAYOUT | mmove32.m.x：被搬元素的位序反转 | 被检出，T0，结果值；`mmove32.m.x/mmove32.m.x` |
| 534 | launch_config_mutate | F-LAUNCH | mmove32.m.x：只搬元素的低半部位 | 被检出，T0，结果值；`mmove32.m.x/mmove32.m.x` |

## mmove64.m.x（12 个）

被检出 12

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 523 | mask_boundary | F-BOUND | mmove64.m.x：位置取模差一（最后一个元素取不到） | 被检出，T3，结果值；`mmove64.m.x/boundary_last_element-pos7-value-55` |
| 527 | index_replace | F-IDX | mmove64.m.x：元素下标与邻居互换（列号的第 0 位翻转） | 被检出，T0，结果值；`mmove64.m.x/mmove64.m.x` |
| 531 | layout_assume | F-LAYOUT | mmove64.m.x：被搬元素的位序反转 | 被检出，T0，结果值；`mmove64.m.x/mmove64.m.x` |
| 535 | launch_config_mutate | F-LAUNCH | mmove64.m.x：只搬元素的低半部位 | 被检出，T0，结果值；`mmove64.m.x/mmove64.m.x` |

## mmove8.x.m（13 个）

被检出 13

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 540 | mask_boundary | F-BOUND | mmove8.x.m：位置取模差一（最后一个元素取不到） | 被检出，T3，结果值；`mmove8.x.m/alternating_sign-pos-4294967297` |
| 544 | index_replace | F-IDX | mmove8.x.m：元素下标与邻居互换（列号的第 0 位翻转） | 被检出，T0，结果值；`mmove8.x.m/mmove8.x.m` |
| 548 | layout_assume | F-LAYOUT | mmove8.x.m：读出的元素位序反转 | 被检出，T0，结果值；`mmove8.x.m/mmove8.x.m` |
| 552 | launch_config_mutate | F-LAUNCH | mmove8.x.m：只读元素的低半部位 | 被检出，T3，结果值；`mmove8.x.m/alternating_sign-pos1` |
| 556 | arith_replace | F-ARITH | mmove8.x.m：值按元素位宽符号扩展，而不是零扩展 | 被检出，T3，结果值；`mmove8.x.m/alternating_sign-pos1` |

## mmove16.x.m（13 个）

被检出 13

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 541 | mask_boundary | F-BOUND | mmove16.x.m：位置取模差一（最后一个元素取不到） | 被检出，T3，结果值；`mmove16.x.m/alternating_sign-pos1023` |
| 545 | index_replace | F-IDX | mmove16.x.m：元素下标与邻居互换（列号的第 0 位翻转） | 被检出，T0，结果值；`mmove16.x.m/mmove16.x.m` |
| 549 | layout_assume | F-LAYOUT | mmove16.x.m：读出的元素位序反转 | 被检出，T0，结果值；`mmove16.x.m/mmove16.x.m` |
| 553 | launch_config_mutate | F-LAUNCH | mmove16.x.m：只读元素的低半部位 | 被检出，T0，结果值；`mmove16.x.m/mmove16.x.m` |
| 557 | arith_replace | F-ARITH | mmove16.x.m：值按元素位宽符号扩展，而不是零扩展 | 被检出，T3，结果值；`mmove16.x.m/alternating_sign-pos-9223372036854775808` |

## mmove32.x.m（13 个）

被检出 13

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 542 | mask_boundary | F-BOUND | mmove32.x.m：位置取模差一（最后一个元素取不到） | 被检出，T3，结果值；`mmove32.x.m/alternating_sign-pos-1` |
| 546 | index_replace | F-IDX | mmove32.x.m：元素下标与邻居互换（列号的第 0 位翻转） | 被检出，T0，结果值；`mmove32.x.m/mmove32.x.m` |
| 550 | layout_assume | F-LAYOUT | mmove32.x.m：读出的元素位序反转 | 被检出，T0，结果值；`mmove32.x.m/mmove32.x.m` |
| 554 | launch_config_mutate | F-LAUNCH | mmove32.x.m：只读元素的低半部位 | 被检出，T0，结果值；`mmove32.x.m/mmove32.x.m` |
| 558 | arith_replace | F-ARITH | mmove32.x.m：值按元素位宽符号扩展，而不是零扩展 | 被检出，T3，结果值；`mmove32.x.m/alternating_sign-pos-9223372036854775808` |

## mmove64.x.m（12 个）

被检出 12

| 编号 | 算子 | 故障类 | 改写 | 结论 |
|---:|---|---|---|---|
| 131 | cast_remove | F-CAST | 浮点描述符：忽略舍入模式（一律 RNE）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/e4m3-to-e5m2_rup` |
| 132 | cast_remove | F-CAST | 整数描述符：忽略舍入模式（一律 RNU）（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 133 | cast_remove | F-CAST | 整数描述符：忽略饱和位（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 134 | cast_remove | F-CAST | 整数描述符：符号翻转（与其他指令共用） | 被检出，T1，结果值；`mconv.ew/bf16-to-i64sat_rod` |
| 135 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-fp16-reserved-b11` |
| 136 | zt_tuple（Ztt 特有） | F-TUPLE | 浮点描述符：保留的舍入码被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-rnd-code-10-fp16` |
| 137 | zt_tuple（Ztt 特有） | F-TUPLE | 整数描述符：保留位被接受（与其他指令共用） | 被检出，T3，准备阶段异常；`mmov.m.m/desc-i32-reserved-b17` |
| 151 | sync_remove | F-ORDER | 从不报告 amestatus.UN（不支持的元组被悄悄接受）（与其他指令共用） | 被检出，T1，UN 状态；`mcolbcast.ew.x/U-bf16` |
| 543 | mask_boundary | F-BOUND | mmove64.x.m：位置取模差一（最后一个元素取不到） | 被检出，T3，结果值；`mmove64.x.m/boundary_last_element-pos-1` |
| 547 | index_replace | F-IDX | mmove64.x.m：元素下标与邻居互换（列号的第 0 位翻转） | 被检出，T0，结果值；`mmove64.x.m/mmove64.x.m` |
| 551 | layout_assume | F-LAYOUT | mmove64.x.m：读出的元素位序反转 | 被检出，T0，结果值；`mmove64.x.m/mmove64.x.m` |
| 555 | launch_config_mutate | F-LAUNCH | mmove64.x.m：只读元素的低半部位 | 被检出，T0，结果值；`mmove64.x.m/mmove64.x.m` |

## 没有被任何用例检出的 9 个变异体

| 编号 | 算子 | 改写 | 战役结论 | 分析 |
|---:|---|---|---|---|
| 116 | zt_flags（Ztt 特有） | 浮点→浮点（主机 long double 路径）：signalling NaN 不置 NV | 存活 | 模拟器的 zttDecodeType 只接受规范表里的 6 种浮点编码（Inf=1、Denorm=1，E4M3 除外）和 6 种整数位宽；对每一种能被接受的浮点类型 zttIsSoftFloatType 都为真，所以这个“主机 long double”分支永远不会执行（zttConvertElement 里非 SoftFloat 的浮点↔浮点分支）。 |
| 143 | mask_boundary | 删除寄存器组对齐检查 | 存活 | 未对齐的基址无法携带描述符：msettyp 对未对齐的基址直接抛 Illegal Instruction（探针 B1），于是 Md[基址] 恒为 0，规则 3（UN）先于规则 4（对齐检查）生效 |
| 416 | zt_tuple（Ztt 特有） | 接受浮点↔整数打包 | 存活 | 规范 §6.92 只要求“目的 packed、源非 packed”，没有禁止浮点↔整数；原实现比规范更严（P-4），接受它并算对并不违规，规范级 oracle 不能要求 UN |
| 425 | zt_tuple（Ztt 特有） | 接受浮点↔整数解包 | 存活 | 同 416，方向相反（§6.138） |
| 434 | zt_tuple（Ztt 特有） | pack_factor > 4 个累加器不再判为不支持 | 存活 | pack_factor > 4 的只有 Int4/Uint4（8），它们在 asettyp 阶段就被置 UN（P-3），mmov.m.a 的这道门控被遮住 |
| 486 | arith_replace | 主机 long double 路径：floor 换成 ceil | 存活 | 模拟器的 zttDecodeType 只接受规范表里的 6 种浮点编码（Inf=1、Denorm=1，E4M3 除外）和 6 种整数位宽；对每一种能被接受的浮点类型 zttIsSoftFloatType 都为真，所以这个“主机 long double”分支永远不会执行（mfrint 取整的 switch 分支）。 |
| 487 | arith_replace | 主机 long double 路径：nearbyint 换成 floor | 存活 | 模拟器的 zttDecodeType 只接受规范表里的 6 种浮点编码（Inf=1、Denorm=1，E4M3 除外）和 6 种整数位宽；对每一种能被接受的浮点类型 zttIsSoftFloatType 都为真，所以这个“主机 long double”分支永远不会执行（同上）。 |
| 488 | arith_replace | 主机 long double 路径：ceil 换成 floor | 存活 | 模拟器的 zttDecodeType 只接受规范表里的 6 种浮点编码（Inf=1、Denorm=1，E4M3 除外）和 6 种整数位宽；对每一种能被接受的浮点类型 zttIsSoftFloatType 都为真，所以这个“主机 long double”分支永远不会执行（同上）。 |
| 489 | arith_replace | 主机 long double 路径：trunc 换成 floor | 存活 | 模拟器的 zttDecodeType 只接受规范表里的 6 种浮点编码（Inf=1、Denorm=1，E4M3 除外）和 6 种整数位宽；对每一种能被接受的浮点类型 zttIsSoftFloatType 都为真，所以这个“主机 long double”分支永远不会执行（同上）。 |

