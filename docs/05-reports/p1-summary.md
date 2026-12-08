# P1 数据类型覆盖报告

> 日期：2026-12-07　范围：R2 的 20 条指令里带类型维度的 12 条（`mmove{8,16,32,64}.{m.x,x.m}` 8 条不读类型，无此项）
> 被测实现：AME_gem5 `gem5.opt` 25.1.1.1-dev（2026-11-18 17:06:12 编译）
> 数据：`results/p1/results.jsonl`（4985 例）、`results/p1-flags/results.jsonl`（904 例）、`results/bugs/`（7 例最小复现，含完整工件）
> 矩阵附录：[p1-dtype-matrix.md](p1-dtype-matrix.md)（由 `tools/p1_report.py` 生成）

## 1. 结论

- 18 种标准类型在 12 条指令上共测 **4985 个类型元组用例 + 904 个标志探针**：
  3207 个通过，506 个是模拟器不支持的组合（置 UN 且目的寄存器逐位不变），1173 个是规范明文禁止、模拟器正确拒绝的组合，
  2 个组合无法构成（Int4/Uint4 装不进累加器），**97 个结果与规范不符**。
- 97 个不符归并为 **2 个 bug**：
  - [BUG-001](../04-bugs/BUG-001-mfrint-spurious-nx.md)：`mfrint{m,n,p,z}.ew` 对非整数输入多置 `amefflags.NX`（结果值正确）。
  - [BUG-002](../04-bugs/BUG-002-mconv-int128-to-float.md)：`mconv.ew` Int128/Uint128 → FP32/FP64 忽略舍入模式、不报 NX，默认 RNE 模式下也会错 1 ulp。
- 除这两个 bug 外，**所有被接受的类型元组结果值全部正确**；所有置 UN 的情况目的寄存器和标志都未被改动；没有非预期 trap。
- 用户之前完全没测过的 FP16、BF16、FP8、Int4 等类型，在 12 条指令上现在都有了结论（见第 4 节）。

## 2. 方法

**口径。** Ztt v0.6 §2.4.4 规定支持的类型集合由实现决定，靠执行后查看 `amestatus.UN` 来发现。所以：

- 模拟器**接受**的元组，结果和标志必须符合规范，否则是 bug；
- 模拟器**拒绝**（置 UN）的元组是合法的实现选择，只记入支持矩阵，但必须保证目的寄存器和标志不变。

**两类用例**（`gen/p1_generate.py`）：

| 类别 | 含义 | 用例数 |
|---|---|---|
| A | 按规范结果写预期的"接受或 UN"探针 | 3812 |
| U | 规范明文禁止的组合，要求置 UN 且目的不变（如 mfrint 带整数、bcast 用 packed 类型、mmov 描述符不一致） | 1173 |

**期望值来源。** 全部来自独立黄金模型 `model/ztt.py`，不取自模拟器。

**值集合。** 浮点源用 16 个特殊值（±0、±Inf、qNaN、sNaN、最大/最小有限值、最小正规数、最小次正规数、1±ulp、1/3、2^-20 等）
加边界值；整数源用边界值（0、±1、最大最小值及其邻值）；packed 类型按方块数扩展到 32/64/128 个元素。

**标志探针**（`gen/p1_mfrint_flags.py`）。矩阵显示 mfrint 标志异常后，另生成 904 个"每个用例只放一种输入值"的探针，
把异常归到具体的输入类别。

## 3. 数字

| 指令 | 用例 | 通过 | 不支持（UN，目的完好） | 规范要求拒绝，已正确拒绝 | 无法构成元组 | **不符** |
|---|---:|---:|---:|---:|---:|---:|
| mconv.ew | 2312 | 2291 | 0 | – | – | **21** |
| mfrintm/n/p/z.ew | 1264 | 68 | 0 | 1120 | – | **76** |
| mpack.ew.x | 579 | 336 | 240 | 3 | – | 0 |
| munpack.ew.x | 603 | 336 | 264 | 3 | – | 0 |
| mmov.m.m | 55 | 48 | 0 | 7 | – | 0 |
| mmov.a.m | 54 | 46 | 2 | 6 | – | 0 |
| mmov.m.a | 54 | 46 | 0 | 6 | 2 | 0 |
| mcolbcast / mrowbcast.ew.x | 64 | 36 | 0 | 28 | – | 0 |
| **合计** | **4985** | **3207** | **506** | **1173** | **2** | **97** |

另有 mfrint 标志探针 904 个：272 通过，632 多置 NX（见 BUG-001）。

## 4. 各指令的类型支持情况

| 指令 | 模拟器支持的类型 | 不支持的类型（UN） | 备注 |
|---|---|---|---|
| **mconv.ew** | **18 种源 × 18 种目的全部接受**（6 种浮点各 6 种舍入、12 种整数各 4 种舍入 × 饱和开关，共 132 种目的变体） | 无 | 只有 Int128/Uint128 → FP32/FP64 算错（BUG-002） |
| **mfrint ×4** | FP16/BF16/FP32/FP64/E4M3/E5M2 六种浮点任意组合 | 任一侧为整数 | 值全对；标志见 BUG-001 |
| **mpack.ew.x** | 浮点 → 浮点（fp32/fp64 → fp16/bf16/fp8）、整数 → 整数 | 浮点 ↔ 整数跨类别 | 跨类别全部 UN；规范只要求"目的 packed、源非 packed" |
| **munpack.ew.x** | 同上（方向相反） | 浮点 ↔ 整数跨类别 | 源寄存器保持不变（已验证） |
| **mmov.m.m** | 48 种类型变体全部通过（含 packed 的 fp16/bf16/fp8/i4 和 wide 的 f64/i64/i128） | 描述符不一致 → UN | 含"同类型不同舍入位"也判为不一致 |
| **mmov.a.m / mmov.m.a** | 46 种通过；packed 类型跨多个累加器、wide 类型跨多个 M 寄存器都正确 | Int4/Uint4 作累加器类型；描述符不一致 → UN | Int4/Uint4 在 `asettyp` 阶段就置 UN |
| **mcolbcast / mrowbcast.ew.x** | FP32、FP64（各 6 种舍入）、Int32/64/128、Uint32/64/128 | 所有 packed 类型；描述符不一致 | 两者都是规范明文要求拒绝的 |

之前用户测试只用过 i32、f32、i16 三种类型；现在上表每一格都有对应的用例和读回证据。

## 5. 发现的 bug

| 编号 | 指令 | 问题 | 严重度 |
|---|---|---|---|
| [BUG-001](../04-bugs/BUG-001-mfrint-spurious-nx.md) | mfrint{m,n,p,z}.ew | 非整数输入多置 `amefflags.NX`；19/36 个类型对 × 4 个方向 | 中低（值正确，粘滞标志错） |
| [BUG-002](../04-bugs/BUG-002-mconv-int128-to-float.md) | mconv.ew | Int128/Uint128 → FP32/FP64：舍入模式失效、不报 NX、RNE 下错 1 ulp | 中高 |

两个 bug 都附有最小复现（`cases/bugs/`）、目标地址、执行名、读回值和模拟器源码级的根因。

## 6. 规范层面的观察（不是模拟器 bug）

| 编号 | 观察 | 建议 |
|---|---|---|
| P-1 | NaN / ±Inf 转成整数时的**结果值**规范没有定义（§6.2.3 只要求置 NV）。模拟器的做法是 NaN → 0，±Inf → ±2^n 再按目的类型饱和或回绕。测试按"钉住实现"全部通过。 | 规范应明确结果值 |
| P-2 | mfrint 源和目的类型不同、且整数结果在目的类型里不可表示时用哪种舍入，规范有歧义（§6.34 说"指令方向覆盖目的舍入模式字段"）。实测与"按目的描述符的舍入字段"一致：例如 `mfrintm` 把 FP32 最大值转到 FP16 得到 +Inf 而不是 65504。 | 规范应写明该舍入只作用于取整，不作用于表示转换 |
| P-3 | Int4/Uint4 无法作为累加器类型：累加器永远只放一个方块，4 位类型的 pack_factor 是 8，超过 4 个累加器，`asettyp` 直接置 UN。 | 规范应明确说明 |
| P-4 | mpack/munpack 拒绝浮点 ↔ 整数，比规范文字（§6.92/§6.138）更严。属于允许的实现选择，但文档里没有写明。 | 实现文档应列出 |

## 7. P0 报告里 6 条怀疑点的处置

| 编号 | 怀疑 | 结论 |
|---|---|---|
| H1 | mconv 的 NaN 可能保留 payload 而不是 canonical NaN | **不是 bug**：所有浮点组合里 qNaN/sNaN 都变成目的类型的 canonical NaN，sNaN 置 NV |
| H2 | mfrint 在 BF16 上走另一条代码路径 | 属实，但表现为标志位问题 → BUG-001 |
| H3 | NaN/±Inf → 整数的结果值 | 规范未定义 → P-1 |
| H4 | mfrint 混合类型遇到不可表示的整数 | → P-2 |
| H5 | mpack/munpack 跨类别置 UN 是否违反规范 | 不违反 → P-4 |
| H6 | mfrint 对 −0.5 的符号处理 | **不是 bug**：floor(−0.5) = −1，其余三个方向得 −0 且保号，全部正确 |

## 8. 过程中我自己的错误（如实记录）

生成器和用例在本阶段出过错，都是被"试点结果的分布异常规整"暴露出来的：

| 现象 | 实际原因 | 如果没发现的后果 |
|---|---|---|
| 试点里 bcast 的 36 个用例全部错在第 0 个字 | 我把标量寄存器号写成 `rs1: 0`（x0 恒为 0），a0 其实是 x10 | 会把我的错当成模拟器的 bug |
| 宽类型（f64/i64/i128）全部在目标指令之前 trap | 我给组内每个寄存器都 `msettyp`；规范只允许（也只需要）基址寄存器设类型 | 同上 |
| packed 浮点累加器的"第二个方块"对不上 | 生成器对期望值忘了做类型编码，修正时又对种子编码了两次 | 同上 |
| 生成器跑 5 分钟不出结果 | 值集合的兜底逻辑在枚举 2^32 个 FP32 编码 | 浪费时间 |

每一条都是先看实际读回值、再和预期逐位比较后才判定责任方的。两个 bug 的最小复现都单独重跑并保留了完整工件。

## 9. 没有覆盖到的

- Int4/Uint4 与 Int128/Uint128 之间的 mconv：需要的 M 寄存器超过 32 个，测试环境无法构造（矩阵里是空格）。
- Int4/Uint4 作为累加器的任何操作（见 P-3）。
- 同一值的多种元素、原地操作、越界索引、槽位边界：P2。
- FP16 全部 65536 个位型的穷举：需要"一个 ELF 批量跑上千向量"的 harness，放到 P2。

## 10. 复现

```bash
cd ~/ztt-ame-test
python3 gen/p1_generate.py && python3 gen/p1_mfrint_flags.py && python3 gen/bug_repro.py   # 重新生成用例
bash runner/run_host.sh --manifest cases/p1/manifest.jsonl --out results/p1 -j 12 --light    # 4985 例，约 15 分钟
bash runner/run_host.sh --manifest cases/p1-flags/manifest.jsonl --out results/p1-flags -j 8 --light
bash runner/run_host.sh --out results/bugs cases/bugs/BUG-*.json                             # 保留完整工件
python3 tools/p1_report.py cases/p1/manifest.jsonl results/p1/results.jsonl -o docs/05-reports/p1-dtype-matrix.md
python3 tools/p1_flags_summary.py
python3 tools/p1_export_tsv.py --out results       # 两张汇总表：results/p1-dtype-summary.tsv、p1-flags-summary.tsv
```
