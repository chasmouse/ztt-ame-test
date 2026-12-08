# BUG-002：mconv.ew Int128/Uint128 → FP32/FP64 舍入模式失效、不报 NX，默认模式下也会错 1 ulp

| 项 | 内容 |
|---|---|
| 类别 | S（结果值错误 + 标志位错误） |
| 严重度 | 中高：默认的 RNE 模式下结果值就可能错 1 ulp；RTZ/RDN/RUP/RNO 四种模式的结果等同于 RNE；不精确时不报 NX |
| 被测实现 | AME_gem5 `build/RISCV/gem5.opt`，25.1.1.1-dev，2026-11-18 17:06:12 编译 |
| 规范 | Ztt v0.6 §6.30（mconv.ew）、§2.4.3（舍入模式字段）、§6.2.3 |
| 状态 | 新发现，未上报 |

## 1. 规范要求

§6.30：`mconv.ew` "converts each element … from the source datatype to the destination datatype"，遵循通用数据类型规则。
§6.2.3："AME floating-point rounding is selected by the destination datatype"；"NX is set whenever the delivered finite result
differs from the exact mathematical result because of rounding"。
所以 Int128 → FP32 必须按目的描述符的舍入模式舍入，且只要不精确就必须置 NX。

## 2. 现象（三个侧面）

最小复现都在 `cases/bugs/`，源是 Int128，m4–m7 每个元素取同一个值，目的是 FP32（m9）：

```bash
bash runner/run_host.sh --out results/bugs cases/bugs/BUG-002-mconv-i128-fp32-rtz.json \
    cases/bugs/BUG-002-mconv-i128-fp32-rne.json cases/bugs/BUG-002-mconv-i128-fp32-double-rounding.json
bash runner/evidence.sh results/bugs mconv.ew/BUG-002-mconv-i128-fp32-rtz
```

**(a) 目的舍入模式被忽略。** 源 = 2^127 − 1，目的 FP32 RTZ：

```
Target address: 0x800007e4
68947000: system.cpu: T0 : 0x800007e4 @ztt_target    : ztt_mconv_ew : Matrix : D={[0000007f_...
ACTUAL amefflags 0x0
FAIL amefflags expected=0x1 actual=0x0
ACTUAL m9 0x7f000000 0x7f000000 ...
FAIL m9[0] expected=0x7effffff actual=0x7f000000
```

向零舍入应得 2^127 − 2^103（`0x7effffff`），实际得到 2^127（`0x7f000000`），这是 RNE 的结果。
RDN、RUP、RNO 同样错，FP64 目的同样错。

**(b) 不精确时不报 NX。** 源 = 2^127 − 1，目的 FP32 RNE：结果 `0x7f000000` 正确，但 `amefflags` 期望 `0x1` 实际 `0x0`。

**(c) 默认模式下也会错 1 ulp（双重舍入）。** 源 = 2^100 + 2^76 + 2^35，目的 FP32 RNE：

```
FAIL m9[0] expected=0x71800001 actual=0x71800000
ACTUAL amefflags 0x1
```

这个值略高于 FP32 的两个相邻数的中点（2^100 + 2^76），正确的 RNE 结果是向上的那个数；
模拟器却给了下面的那个。这一例同时说明：标志位反映的只是第二次舍入。

## 3. 影响范围

P1 类型矩阵（18 种源类型 × 132 种目的类型变体）里，只有 **Int128 / Uint128 → FP32 / FP64** 这 4 个类型对受影响：
24 个变体里 21 个结果错误，另外 3 个（Uint128 → FP32 的 RNE / RMM / RUP）是因为测试值全部溢出而碰巧正确。

- Int128 / Uint128 → FP16、BF16、E4M3、E5M2：全部正确。
- 64 位及以下的整数 → 任何浮点类型：全部正确。
- 只有"有效位超过 64 位、且落在 FP32/FP64 范围内不溢出"的值出问题；溢出的值走另一条分支，结果和标志都对。

## 4. 根因（模拟器源码）

`src/arch/riscv/isa/formats/ztt_arith.isa:794–825`，`zttConvertElement` 的整数→浮点分支：

```cpp
if (zttIsNarrowFloatType(destType)) { … ZttFloatBackend::fromInteger(…); }            // BF16 / FP8：正确
if (sourceType.bits <= 64 && zttIsSoftFloatType(destType)) { … i64_to_f16/f32/f64 … } // ≤ 64 位：正确
return zttRoundFloat(zttWideInteger(raw, sourceType).convert_to<long double>(), destType, &fpEnv);  // 128 位
```

128 位整数先被 `convert_to<long double>()` 转成主机的 `long double`（x86-64 上 64 位有效位）。这一步按主机当前的浮点舍入模式
（默认 RNE）舍入，既不看目的描述符的舍入模式，也不记录标志。随后 `zttRoundFloat`（`ztt_conf.isa:1259–1342`）拿到的是已经被舍过一次的值：
2^127 − 1 在第一步就变成了 2^127，所以后面任何模式都得到 2^127，也看不到不精确。
`zttRoundFloat` 自身是按 `type.rounding` 舍入并置 NX 的，溢出分支也正确——问题全部出在之前的 `long double` 转换上。

## 5. 影响

把 128 位整数转成 FP32/FP64 的程序（例如定点累加结果转回浮点）拿到的值可能差 1 ulp，且没有任何标志提示；
依赖目的舍入模式的代码得到的是 RNE 的结果。

## 6. 修复建议

128 位整数不要经过 `long double`：用和 64 位分支同样的方式按精确整数做一次舍入（模型 `model/ztt.py` 的 `round_to_fp`
接受任意精度的 `mant * 2**exp2`，可作为独立参照）。回归用例：`cases/bugs/BUG-002-*.json`（4 个）、
`cases/p1/mconv.ew/i128-to-fp32*.json`、`u128-to-fp64*.json`。
