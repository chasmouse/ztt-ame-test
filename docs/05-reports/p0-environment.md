# P0 准备阶段报告

> 日期：2026-12-03　范围：仓库、黄金模型、运行器、基线回归、重编译计时
> 被测实现：AME_gem5 `gem5.opt`，版本 25.1.1.1-dev，编译于 2026-11-18 17:06:12（`~/AME_gem5-ztt-v0.6-dev/build/RISCV/gem5.opt`，1,035,637,008 字节）

## 1. 结论

| 任务 | 结果 |
|---|---|
| 0.1 仓库骨架 + git | `~/ztt-ame-test`，`main` 分支，首次提交含本报告 |
| 0.2 黄金模型 | `model/ztt.py`；25 项自检在 Python 3.12 与 3.14 上全部通过 |
| 0.3 批量运行器 | `runner/run.py`；单例约 2 秒，44 例并行约 16 秒 |
| 0.4 基线回归 | 现有 44 个直接指令用例（R2 的 20 条指令）**44/44 PASS**（`results/p0-baseline/summary.tsv`） |
| 0.5 重编译计时 | 单 TU 10–15 秒；全量估 20–40 分钟；改一个 `.isa` 的增量估 10–20 分钟 |

里程碑 M0（"新用例从 JSON 到 PASS/FAIL 全自动"）达成。

## 2. 运行环境（主机已无法直接跑 gem5）

主机 Python 已升到 3.14，缺少 `libpython3.12.so.1.0`；并且 gem5.opt 链接的 `libtcmalloc_minimal.so.4`、`libhdf5_serial*.so.103` 在主机和机器上已有的几个容器里都没有，裸机工具链 `riscv64-unknown-elf-gcc` 也只在容器里有。`ame-env` 容器只挂载了别人的目录，看不到本仓库所在的目录。

解决办法（不改动任何现有容器和共享目录）：

```bash
# 1. 给 ame-env 拍一个只读快照镜像（原容器不受影响）
docker commit -m "snapshot for ztt-ame-test runner" ame-env ame-ztt-runner:p0
# 2. 用快照起自己的长驻容器，挂载自己的家目录
docker run -d --name ztt-env -v "$HOME:$HOME" ame-ztt-runner:p0 sleep infinity
# 3. 补齐 gem5 运行时缺的库，以及抽规范文本要用的 poppler
docker exec ztt-env bash -lc 'apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
    libtcmalloc-minimal4 libhdf5-103-1t64 libhdf5-cpp-103-1t64 poppler-utils'
```

如果 `ztt-env` 不在了，按上面三条重建即可（`ame-ztt-runner:p0` 镜像已保存在本机，1.72 GB）。

## 3. 流水线

```
主机                               ztt-env 容器（以调用者 uid 运行，工件属主为调用者）
bash runner/run_host.sh ...  -->  docker exec  -->  python3 runner/run.py
                                                      --> bash $GUIDE/isa/run.sh case <json>   （riscv64-unknown-elf-gcc）
                                                      --> gem5.opt -d m5out --debug-flags=Exec ...
                                                      --> 解析结论，写 results.jsonl / summary.tsv
```

用法：

```bash
cd ~/ztt-ame-test
bash runner/run_host.sh --out results/p1-mconv -j 8 a.json b.json          # 指定用例
bash runner/run_host.sh --out results/p1 -j 8 --batch list.txt              # 批处理：每行 <case.json>[ 期望结论]
bash runner/run_host.sh --all-existing --out results/p0-baseline -j 8       # 回归现有直接用例
bash runner/run_host.sh --out results/x a.json --suite p1-mconv             # --suite 写进记录
```

每个用例在 `--out` 下产生 `<指令>/<用例名>/case.XXXXXX/`（harness 工件）和汇总文件：

- `results.jsonl`：每例一行，含 `verdict`、`expect_un`、`target_hits`、`mnemonic`、`target_trace`（目标 PC 的首条轨迹行，带执行后寄存器快照）、`actual`（读回值）、`mismatches`、`traps`、工件路径、耗时、用例 sha256、gem5 版本。
- `summary.tsv`：人读的总表。

结论的口径：

| verdict | 含义 |
|---|---|
| `PASS` | 用例的全部检查项相符（含"预期 trap 发生"） |
| `FAIL` | 值或 CSR 失配，或预期的 trap 没发生 |
| `TRAP` | 非预期 trap（记录 mcause / mepc / mtval） |
| `UNRESOLVED` | profile 或初态不是用例假设的样子（acquire 失败、N/UDS 不符等） |
| `HARNESS_ERROR` | 编译错误、模拟器崩溃、超时 |

`target_hits` 是执行轨迹里目标 PC 上的行数。MinorCPU 对同一条指令的每个流水级各打一行，所以通过例常见 93/94/12，只要 ≥1 就说明目标指令确实执行到了；trap 例的 mnemonic 显示 `unknown opcode 0x2b : FAULTING`，是 Illegal Instruction 的直接证据。

## 4. 基线回归

```
summary: PASS=44 total=44      wall=12s (-j 8)
```

44 例 = 20 条指令 × （基础例 + 变化例）+ 4 个 trap 例（mcolbcast.ew.x / mrowbcast.ew.x / mmov.m.a / mmov.a.m 带 `.trap` 的）。

2026-12-08 更正：第一版把 2 个不属于 R2 的直接用例也算进了直接用例，写成 46 例，分解式也写错了。运行器现在只收 R2 的 20 条指令（`runner/run.py` 的 `R2` 列表），`results/p0-baseline/` 里对应的 2 行和证据目录已删除。记录里那 7 个"FAIL 如实保留"的例子属于 Buddy 路线的诊断例，不在直接指令集合内。

基线确认：gem5 二进制（11/18 编译）对现有直接用例没有回归；后续任何改动后用 `--all-existing` 16 秒即可复查。

## 5. 黄金模型（`model/ztt.py`）

设计原则：只用 Python 整数运算，不依赖 `struct`/numpy/SoftFloat，和模拟器的 SoftFloat 后端不共用任何浮点代码。每条规则标注规范节号。

| 模块 | 内容 | 规范依据 |
|---|---|---|
| 描述符 | 编码 / 解码 / 合法性；FP16、BF16、FP32、FP64、E4M3、E5M2 × 6 种舍入；Int4–Int128 × 有无符号 × 饱和 × 4 种舍入 | §2.4.1–2.4.3 |
| 舍入 | `round_to_fp`：精确值 → 目标格式，RNE/RTZ/RDN/RUP/RMM/RNO，NX/UF/OF（舍入后判小） | §6.2.3 |
| 转换 | `convert`：整数↔整数、整数→浮点、浮点↔浮点、浮点→整数；饱和置 SAT，不饱和保留低位 | §6.1.3、§6.1.4、§6.2.2、§6.2.3 |
| mfrint | `frint`：在源精度按 m/n/p/z 取整，再放到目的类型；±Inf 不变，±0 保号 | §6.34–6.37 |
| 布局 | 寄存器影像 ↔ 逻辑元素：unit / packed / wide | §2.3.1、§2.6 |

### 5.1 oracle 自己先被检查（`python3 -m unittest model.test_ztt`）

25 项自检，Python 3.12（容器）与 3.14（主机）均 OK：

- 对 CPython `struct` 的独立比对：FP16 全部 65,536 个位型的解码/编码与 widen→narrow 恒等；20 万个随机 FP32/FP64 的 RNE 舍入；10 万个 FP32→FP16；BF16 对"截断 + 经典 RNE"算法。
- 手推向量：6 种舍入模式（平局、奇偶、RNO 的 jam）、次正规与下溢、溢出（含 RTZ 不溢出的情形）、E4M3/E5M2、NaN 传播、浮点↔整数 4 种舍入、NaN/Inf 的钉住值、mfrint 全部方向（含 -0 的符号）、§6.1.4 四个公式、布局。

### 5.2 自检抓到的模型 bug（记录在此，说明为什么必须先测 oracle）

| bug | 现象 | 修正 |
|---|---|---|
| `quantum = min(e, emin)` 写反 | 所有正规数被当作次正规处理，结果错成天文数字 | 改为 `max` |
| NaN/Inf→整数漏置 NV | 标志位为 0 | 补 `flags \|= NV` |
| ±Inf→整数符号取反 | +Inf 得到 -2^n | 修正条件 |
| `frint` 未屏蔽超宽原始位 | 传入 fp32 位型当 fp16 时行为怪异 | `raw &= mask` |
| 描述符多了一个错误检查 | `i32_sat` 被判为非法 | 删除 |

### 5.3 写测试向量时自己算错的地方（已改正，同样是教训）

- 1.5、2.5 在 FP16 里本来就能精确表示，根本测不到舍入；要用相邻 fp16 数的中点（如 1 + 2^-11）。
- RTZ(65520)→fp16 得 65504 只置 NX 不置 OF：按 IEEE 754，溢出看"无界指数下舍入后的指数"，RTZ 舍入后指数仍是 emax。
- bf16 的指数范围和 fp32 相同，1e30 不会溢出；E5M2 只有 2 位小数，canonical NaN 是 `0x7E`。
- 每个寄存器固定 16 个字：f64 的元素 8 在 word 16 而不是 word 8；i8 一个寄存器 64 个元素。
- RNE(2.5) = 2（偶数），不是 3。
- 此后凡是能由 `struct` 生成的常量一律用 `struct` 生成，不再手算十六进制。

### 5.4 模型显式声明的假设（规范没有定义，测试里必须标明）

| 编号 | 假设 | 依据 |
|---|---|---|
| A1 | canonical quiet NaN = 正号、quiet 位 1、payload 0（RISC-V 惯例） | 规范只说"canonical quiet NaN"，未给位型 |
| A2 | E4M3 只有一种 NaN 编码，不区分 signaling | OCP E4M3FN 定义 |
| A3 | mfrint 混合类型时，整数结果在目的类型不可表示，按目的描述符的舍入字段舍入 | §6.34 说"指令方向覆盖目的舍入字段"，是否也覆盖表示转换有歧义 |
| A4 | NaN / ±Inf → 整数的结果值：规范只要求置 NV；`convert(..., pin=True)` 用模拟器的选择（NaN→0，±Inf→±2^n）以便测试显式"钉住" | §6.2.3 只列了 NV 条件 |

## 6. 规范文本

`资料/Ztt-v0.6.pdf` 已用 `pdftotext -layout` 抽成 `~/ztt-ref/Ztt-v0.6.txt`（8202 行）。草案原文不进仓库，仓库里只放抽取出的需求条目。

常用节的位置（文本行号）：§2.3 方块与操作数形成 403–573；§2.4 数据类型 574–760；§3.2.5 amefflags 1228；§6.1 通用语义 1596–1694（含 6.1.1 校验顺序、6.1.4 整数舍入公式）；§6.2 指令族语义 1716–1810（6.2.3 浮点语义与标志）；§6.24 mcolbcast 2858；§6.30 mconv 3100；§6.34–6.37 mfrint 3251–3390；§6.59 起 mmov/mmove 4110 起。

读规范时确认的几条硬规则（P1/P2 直接用）：

1. **§6.1.1 校验顺序**：编码字段决定的约束（寄存器号、越界索引）先于类型元组检查，前者 Illegal Instruction，后者才是 UN。之前疑问的"bcast 坏索引 + 类型不匹配谁先报"规范是明确的，不是歧义。
2. **§6.2.3 NaN 策略**：任何 NaN 输入产生**目的类型**的 canonical quiet NaN；sNaN 置 NV，qNaN 不置。
3. **§6.1.4 RNU** = `(v >> d) + v[d-1]`，即"就近、平局向 +∞"（-2.5 → -2，2.5 → 3），不是 RNE。
4. **§2.3.2**：mconv 的 N_sq = max(pack_factor)，源和目的都展开到 N_sq 个方块；mpack/munpack 是显式例外。
5. **§6.34 mfrint**："指令的舍入方向覆盖目的数据类型的舍入模式字段"。

## 7. 重编译计时（P3 规划依据）

只读测量，没有碰共享的源码树和 build 目录：按 gem5.opt 的标志（`-std=c++20 -O3 -g`）把 4 个真实 TU 编到 `/tmp`，`nice -n 10`，测量时机器负载 26/32。

| 编译单元 | 源大小 | 耗时 | 目标文件 |
|---|---|---|---|
| `src/arch/riscv/isa.cc` | 61 KB | 15 s | 6.5 MB |
| `src/arch/riscv/pagetable_walker.cc` | 40 KB | 14 s | 5.9 MB |
| `src/arch/riscv/faults.cc` | 13 KB | 12 s | 5.0 MB |
| `src/arch/riscv/pmp.cc` | 10 KB | 10 s | 3.9 MB |

规模：源码 TU 1046 个，目标文件 1899 个共 4.5 GB；树大小 build 6.1 GB + src 93 MB + ext 24 MB。

| 场景 | 估计 | 依据 |
|---|---|---|
| 全量构建 | 20–40 分钟（高负载可到 1 小时） | 4.5 GB 目标文件按上表比例约 3 CPU 小时 / 32 核，再加链接 1 GB 的长尾 |
| 改一个 `.isa` 后的增量 | 10–20 分钟 | 重新生成译码头 + 两个巨型 TU（`inst-constrs.o` 100 MB、`generic_cpu_exec.o` 70 MB）+ 21 个直接依赖 ISA 头的 TU + 链接 |

**对 P3 的建议**：复制源码树时用 `cp -a` 保留时间戳，scons 会认为全部目标都是最新的，**不需要全量构建**；写入 `ZTTM()` 开关后只做一次增量（10–20 分钟）。之后每个变异体靠环境变量激活，一次 gem5 运行约 2 秒。

## 8. P0 期间的观察（都是待验证的假设，不是已确认的 bug）

| 编号 | 观察 | 验证方法 |
|---|---|---|
| H1 | 规范要求 NaN → 目的类型 canonical NaN；模拟器对 FP16/FP32/FP64 走 SoftFloat 转换，可能保留 payload 而非 canonical | mconv f32 的 qNaN（`0x7FC00123`）→ fp16，期望 `0x7E00` |
| H2 | 模拟器的 mfrint 有两条实现路径：FP16/FP32/FP64 走 SoftFloat 的 `roundToInt`，BF16/FP8 走 `long double` 的 `std::floor` 等，标志/NaN/-0 行为可能不一致 | mfrintm.ew bf16：±0.5、-1e-38、sNaN、±Inf，比对结果与 amefflags |
| H3 | NaN/±Inf → 整数的结果值规范未定义（见 A4） | mconv f32 NaN/Inf → i32 / i32_sat，钉住实现行为并记为 P 类 |
| H4 | mfrint 混合类型（f32→fp16）遇到 1e10 这类不可表示的整数时用哪种舍入（见 A3） | mfrintm f32 1e10 → fp16：按 floor 应得 65504，按 RNE 得 inf |
| H5 | mpack/munpack 对浮点↔整数置 UN，是否符合规范待读 §6.53/6.54 确认 | 读规范 + mpack f32→i16 预期例 |
| H6 | mfrintm 对 -0.5：floor = -1、nearbyint/ceil/trunc = -0（保号） | mfrint × 4，bf16 与 fp16 各一遍 |

## 9. 仓库现状

```
ztt-ame-test/
├── README.md
├── model/ztt.py, model/test_ztt.py      黄金模型 + 自检
├── runner/run_host.sh                   主机入口（docker exec）
├── runner/run.py, runner/one.sh         容器内运行器
├── tools/time_compile.sh                重编译计时
├── results/p0-baseline/                 44 例的工件证据 + results.jsonl + summary.tsv
└── docs/05-reports/p0-environment.md    本报告
```

`m5out/`、`*.elf`、`*.o` 不进 git；每个用例保留 `case.json`、生成的 `case.S`、`probe.dis`、`run.log`、`target.log`、`harness.log` 作为读回证据。

## 10. 遗留事项

- GitHub：等全部测完再推送；服务器有 git 2.53 无 gh，届时需要 PAT 或用户自建空仓库 + key。
- P3 前需要用户同意复制 6.2 GB 源码树到 `~` 下（建议 `cp -a`）。
- 服务器 gem5 源码树没有 `.git`，无法核对二进制与源码提交的对应关系；本报告以二进制的 build-info 为准。
