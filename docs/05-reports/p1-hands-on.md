# P1 上手指南（你来测，我来带）

> 约定：**你动手跑测试、看证据、下结论；我给模板、帮你算期望值、一起分析异常。**
> 仓库：测试机上的 `~/ztt-ame-test`

## 0. 登录

```powershell
ssh <测试机>
```

```bash
cd ~/ztt-ame-test
```

四条常用命令（都在这个目录下执行）：

| 想做什么 | 命令 |
|---|---|
| 跑一个用例 | `bash runner/run_host.sh --out results/目录 -j 1 cases/路径/用例.json` |
| 跑一批（并行 8） | `bash runner/run_host.sh --out results/目录 -j 8 a.json b.json ...` |
| 看一个用例的证据 | `bash runner/evidence.sh results/目录 指令/用例名` |
| 生成用例文件 | `python3 gen/某个脚本.py` |
| 存档 | `git add -A && git commit -m "说明"` |

## 1. 先跑示范例，认识工具（这个我已经验证过，结果是 PASS）

```bash
bash runner/run_host.sh --out results/p1-try -j 1 cases/p1/mconv.ew/fp32-to-fp16.json
bash runner/evidence.sh results/p1-try mconv.ew/fp32-to-fp16
```

第一条会打印：

```
PASS          mconv.ew/fp32-to-fp16                          hits=99   ztt_mconv_ew             2.1s
```

- `PASS`：客体程序里所有检查项都相符。
- `hits=99`：执行轨迹里停在目标地址上的行数（每个流水级一行），≥1 就说明目标指令真的执行了。
- `ztt_mconv_ew`：执行到的指令名。

第二条打印证据。这次运行的工件存在仓库的 `results/p1-try/` 下，测试记录需要的几样东西都在里面：

| 证据 | 行 |
|---|---|
| 目标地址 | `Target address: 0x800007c0` |
| 执行名称 + 执行后寄存器快照 | `... @ztt_target : ztt_mconv_ew : Matrix : D={[00000080_007c00fc_...` |
| 初态是否就绪 | `N=4 UDS=32 owner=0 MS=1`（N=4、单位类型 32 位、已取得所有权） |
| 读回值 | `ACTUAL m4 0x80000000 0xfc007c00 ...`、`ACTUAL amestatus 0x0`、`ACTUAL amefflags 0x17` |
| 结论 | `PASS case` |

## 2. 读懂这个用例文件

`cases/p1/mconv.ew/fp32-to-fp16.json`（由 `gen/p1_generate.py` 生成）：FP32 → FP16 的逐元素转换。

| 字段 | 这个用例里是什么 | 含义 |
|---|---|---|
| `instruction` / `fields` | `mconv.ew`，`ms1=1, md=4` | 被测指令：把 m1、m2 里的 FP32 值转成 FP16，写进 m4 |
| `types` | m1、m2 = `0x20300120`；m4 = `0x14300110` | 类型描述符。`0x20300120` 是 FP32，`0x14300110` 是 FP16 |
| `tiles` | m1 = +0、−0、±Inf、NaN、±最大值、±最小正规数、±最小次正规数、±1、1/3、2^-20；m2 = ±1.5、±0.5、±2.5、±2、±4、±0.75、±1.25、0.125、6；m4 = `0xffffffff`×16 | 初态。m4 是读回用的寄存器，先填哨兵：如果指令没写，读回还是全 1，一眼就能看出来 |
| `expect` | m4 = 期望结果；`amestatus` = 0、`amefflags` = 0x17、`amexsat` = 0 | 预期。标志 0x17 = NV、OF、UF、NX：输入里有 NaN，有超出 FP16 范围的值，有变成次正规数的小值 |

**期望值不取自模拟器**：全部由独立的黄金模型 `model/ztt.py` 算出（纯整数运算实现 IEEE 舍入），和模拟器不共用任何浮点代码。

**常用描述符**：FP16 `0x14300110`、BF16 `0x20300110`、FP32 `0x20300120`、FP64 `0x2C300140`、Int8 `0x40000008`、Int16 `0x40000010`、Int32 `0x40000020`、Uint8 `0x8`、Uint16 `0x10`、Uint32 `0x20`。

## 3. 练习：改一个数，先算后跑（大约 10 分钟）

把 m2 的第 0 个元素从 1.5 改成 2.5，也就是把 `tiles.m2` 的第 0 个字从 `0x3fc00000` 改成 `0x40200000`。

1. **先想清楚会改到哪里**：m2 是源的第 2 个方块，它的第 0、1 个元素转成 FP16 后装在 m4 的第 8 个字里（低 16 位是第 0 个元素，高 16 位是第 1 个元素）。
2. 用 Python 把新值转成 FP16 的十六进制（**不要手算，我就算错过**：把 FP16 的 2.5 写成了 `0x4020`，跑出来才发现）：
   ```bash
   python3 -c "import struct; print('%04x' % struct.unpack('<H', struct.pack('<e', 2.5))[0])"
   ```
   得到 `4100`，所以期望的第 8 个字是 `0xbe004100`（高半字 `be00` 是没有改动的 −1.5）。
3. 把 `tiles.m2` 的第 0 个字和 `expect.m4` 的第 8 个字改掉，另存为 `cases/p1/mconv.ew/fp32-step3.json`，跑一遍，应当 PASS。
4. **只改输入、不改期望再跑一遍**，看看 FAIL 长什么样：`FAIL m4[8] expected=0xbe003e00 actual=0xbe004100`，这就是发现 bug 时最关键的证据行。

## 4. 预期 UN 的例子

规范规定：类型组合不支持时置 `amestatus.UN`，且不做任何其他状态改变（§6.1.3）。所以 UN 用例的预期是"状态位 = 1，读回值等于旧值"。

`cases/p1/mcolbcast.ew.x/U-fp16.json`：用 packed 类型 FP16 做列广播。§6.24/§6.106 规定 packed 类型是不支持的。

```bash
bash runner/run_host.sh --out results/p1-try -j 1 cases/p1/mcolbcast.ew.x/U-fp16.json
bash runner/evidence.sh results/p1-try mcolbcast.ew.x/U-fp16
```

| 字段 | 值 | 含义 |
|---|---|---|
| `fields` | `ms2=1, rs1=10, md=8`；`registers` 里 `a0=2` | 把 m1 的一列（列号取自 a0）广播到 m8 |
| `types` | m1、m8 = `0x14300110`（FP16） | 源和目的都是 packed 类型 |
| `tiles` | m8 = `0xffffffff`×16 | 目的先填哨兵 |
| `expect` | m8 = `0xffffffff`×16；`amestatus` = 1 | 置 UN，且目的一个字节都没变 |

读回：`ACTUAL amestatus 0x1`，`ACTUAL m8 0xffffffff 0xffffffff ...`。这次运行的工件也在 `results/p1-try/` 下。

## 5. 口径与记录

- **bug** = 模拟器接受了类型组合（没置 UN）但结果或标志位不对；或者置了 UN 却改了目的寄存器；或者本该正常执行却 trap。
- **不是 bug**：拒绝了某组类型（UN）——规范明确说支持哪些类型由实现决定。
- 每测完一组就 `git add -A && git commit -m "..."`。证据文件（反汇编、轨迹、读回值）运行器会自动留在 `results/` 下并一起提交。
- 遇到看不懂的输出，把这两样发我：运行器打印的 `summary` 那几行，和 `bash runner/evidence.sh ...` 的输出。

## 6. 接下来

这份指南只带一个用例走一遍流程。完整的类型矩阵、边界用例和变异测试已经跑完，结论见：

| 内容 | 报告 |
|---|---|
| 18 种类型 × 12 条带类型的指令，4985 例 + 904 个标志探针 | [p1-summary.md](p1-summary.md)、矩阵附录 [p1-dtype-matrix.md](p1-dtype-matrix.md) |
| 4245 个边界/值策略用例 | [../02-test-plans/p3-boundary-coverage.md](../02-test-plans/p3-boundary-coverage.md) |
| 133 个变异体，衡量用例的检出能力 | [p3-summary.md](p3-summary.md) |
