# BUG-001：mfrint{m,n,p,z}.ew 对非整数输入多置 amefflags.NX

| 项 | 内容 |
|---|---|
| 类别 | S（标志位错误） |
| 严重度 | 中低：四个方向的结果值全部正确，错的是粘滞标志 `amefflags.NX` |
| 被测实现 | AME_gem5 `build/RISCV/gem5.opt`，25.1.1.1-dev，2026-11-18 17:06:12 编译 |
| 规范 | Ztt v0.6 §6.34–6.37（mfrintm/n/p/z）、§6.2.3、§3.2.5 |
| 状态 | 新发现，未上报 |

## 1. 规范要求

§6.34（其余三个方向措辞相同）：

> For a standard floating-point operand, infinity is unchanged, zero preserves its sign, and **a representable integral result is exact**.

§6.2.3：

> NX is set whenever the delivered finite result differs from the exact mathematical result because of rounding.

mfrint 的结果就是 floor / ceil / trunc / nearest 的精确值，和"精确数学结果"没有差异，所以**任何输入都不应置 NX**；唯一的标志是 sNaN 输入置 NV。

## 2. 现象

只要输入带小数部分，模拟器就置 `amefflags.NX`；结果值正确。

最小复现 `cases/bugs/BUG-001-mfrintm-fp16-1.5.json`（另外三个方向各有一个同名格式的用例：`BUG-001-mfrint{n,p,z}-fp16-1.5.json`，
现象相同）：`mfrintm.ew m8, m1`，FP16 → FP16，m1 的 32 个元素全是 1.5。

```bash
bash runner/run_host.sh --out results/bugs cases/bugs/BUG-001-mfrintm-fp16-1.5.json
bash runner/evidence.sh results/bugs mfrintm.ew/BUG-001-mfrintm-fp16-1.5
```

```
Target address: 0x8000079c
63531000: system.cpu: T0 : 0x8000079c @ztt_target    : ztt_mfrintm_ew : Matrix : D={[003c003c_...
N=4 UDS=32 owner=0 MS=1
ACTUAL amestatus 0x0
ACTUAL amefflags 0x1
FAIL amefflags expected=0x0 actual=0x1
ACTUAL amexsat 0x0
ACTUAL m8 0x3c003c00 0x3c003c00 ...          # 32 个 1.0，结果正确
```

## 3. 影响范围

类型矩阵（`results/p1/results.jsonl`，四个方向表现完全相同）。行是源类型，列是目的类型；`NX` 表示非整数输入会多置 NX，`ok` 表示标志正确：

| 源 \ 目的 | fp16 | bf16 | fp32 | fp64 | e4m3 | e5m2 |
|---|---|---|---|---|---|---|
| fp16 | **NX** | ok | **NX** | **NX** | ok | ok |
| bf16 | ok | **NX** | **NX** | **NX** | ok | ok |
| fp32 | ok | ok | **NX** | **NX** | ok | ok |
| fp64 | ok | ok | ok | **NX** | ok | ok |
| e4m3 | **NX** | **NX** | **NX** | **NX** | **NX** | ok |
| e5m2 | **NX** | **NX** | **NX** | **NX** | ok | **NX** |

36 个类型对里 19 个受影响，× 4 个方向 = 76 个用例（`tools/p1_report.py` 分类为 `WRONG`，失配项只有 `amefflags`）。

单值探针（`cases/p1-flags/`，904 个用例，每个用例全部元素放同一个值）给出的规律：

| 输入类别 | 标志 |
|---|---|
| 整数（1、2、−1）、±0、±Inf、qNaN、max_finite | 正确（无标志） |
| sNaN | 正确（只置 NV） |
| 任何非整数：0.5、1.5、2.5、0.75、3.5、1±eps、1/3、1/5、2/3、1024.5、min_normal、min_normal×1.5、各种次正规数 | **多置 NX** |

## 4. 根因（模拟器源码）

`src/arch/riscv/isa/formats/ztt_conf.isa:640–659`，`zttSoftFloatRoundToInt` 调用 SoftFloat 的
`f16_roundToInt(x, mode, true)` / `f32_roundToInt(..., true)` / `f64_roundToInt(..., true)`。
第三个参数 `exact = true` 的含义正是"结果与输入不同（即输入带小数部分）时报告不精确"。
SoftFloat 的标志是全局累加、在 `ZttFpEnv::commit`（`ztt_conf.isa:237–241`）时一次性并入 `amefflags`，
于是这个"不精确"变成了架构可见的 NX。BF16 / FP8 目的以及"源比目的宽"的组合标志正确，从现象推断它们不经过这个
调用（内部路径我没有逐行核实）——同一条指令的标志行为取决于内部实现路径，这本身也说明它不是有意的架构行为。

## 5. 影响

`amefflags` 是粘滞的（§3.2.5）。任何用 mfrint 处理非整数数据的程序，之后都会带着 NX 运行；
用 NX 判断"是否发生过精度损失"的软件（例如在类型转换前后检查）会得到假阳性。

## 6. 修复建议

调用 SoftFloat `roundToInt` 时把 `exact` 置为 `false`（BF16 后端的 `roundToInt` 同理），并在
`ztt_float.test.cc` 里补一个"非整数输入不置 NX"的用例。回归用例：`cases/p1-flags/`（904 个）、
`cases/bugs/BUG-001-mfrintm-fp16-1.5.json`。
