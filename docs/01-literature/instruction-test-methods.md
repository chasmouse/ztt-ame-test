# 指令正确性测试：文献综述与本次的方法选择

> 日期：2026-12-07　适用：Ztt v0.6 里 R2 的 20 条指令
> 相关：[P1 数据类型覆盖报告](../05-reports/p1-summary.md)　[P3 变异测试方法](../03-mutation/p3-method.md)　[P3 结果报告](../05-reports/p3-summary.md)

## 1. 问题：怎样判断一组指令测试"够不够"

功能覆盖率只说明"哪些指令/分支被执行过"，说明不了"实现错了能不能被发现"。指令集测试文献里有三类互补的做法：

| 做法 | 代表 | 回答的问题 | 局限 |
|---|---|---|---|
| 规范驱动的值域测试 | Herdt 等，Towards Specification and Testing of RISC-V ISA Compliance（DATE 2020） | 每种寄存器/立即数的取值范围是否都测了 | 测不出来"哪些实现错误会漏" |
| 变异测试 / 变异分析 | Jia & Harman 的综述（IEEE TSE 37(5), 2011）；Herdt 等 ASP-DAC'21；Riese 等 VLSI-SoC 2021 | 现有测试能检出多少种人为注入的错误 | 等价变异体、算子选择、运行开销 |
| 蜕变测试 | Riese 等 VLSI-SoC 2021 | 不依赖参考模型，用指令之间的关系做判据 | 需要为每条指令设计关系 |

另有随机程序生成（riscv-torture、riscv-dv）和形式化（riscv-formal），目标是验证某个具体实现，不做"规范符合性"的判定，本次没有采用。

## 2. 变异测试的基本概念（Jia & Harman 2011）

- **变异算子**：对被测程序做一次小的语义改动（换运算符、改常量、删语句……），每个改动产生一个**变异体**。
- **检出**：至少有一个测试在变异体上的输出与原程序不同。**变异得分** = 被检出的变异体 / 可检出的变异体。
- **等价变异体**：改动不改变程序行为（或在给定环境下不可达），任何测试都杀不死；它们使得分无法达到 100%，必须逐个人工分析。
- **耦合效应**：简单的变异体能代表真实的复杂错误，所以用简单算子衡量测试强度是合理的。

迁移到指令模拟器时的特殊之处（Herdt 等和 Riese 等都指出）：**参考实现就是 ISS 本身**，判定基准是"寄存器、内存、PC 与原实现不同"；算子要按 ISA 的结构来定义，而不是按 C++ 语法。

## 3. RISC-V 指令级的两项直接相关工作

### 3.1 Herdt, Tempel, Große, Drechsler. Mutation-based Compliance Testing for RISC-V（ASP-DAC'21）

- 在参考 ISS 的执行单元里按 **9 个类**注入变异：M1 屏蔽寄存器的一个位、M2 屏蔽立即数的一个位、M3 替换常量、M4 替换 load/store 宽度、
  M5 替换源/目的寄存器（含 x0）、M6 替换立即数类型、M7 替换一元运算、M8 替换二元运算（区分计算类与关系类）、M9 把 trap 检查挪到执行之后。
- 流程：变异生成 → 用合规测试集过滤 → 存活体交给 angr 符号执行求解 → 解转成测试用例。共 2455 个变异体。
- 结果：官方合规测试集检出 92.2%；规范驱动的测试集再检出剩余的 47.4%；符号执行把最后 101 个全部检出。
- 找到的 4 类测试漏洞：**移位量只取低 5 位的掩码**没测；**分支立即数的掩码**没测（后退跳转、大偏移）；**trap 前不得产生副作用**没测
  （JAL/JALR 地址未对齐时 RD 不该被改）；**JAL/JALR 的返回地址**算错测不出来。还用扩充后的测试集在 GRIFT 模拟器里发现了一个真实 bug。

**对本任务的启示**：(1) 在 ISS 里注入、以参考实现为基准的框架可以直接用；(2) M1–M9 要按 Ztt 的结构重新定义（见 P3 方法第 3 节）；
(3) "掩码/边界值"和"异常与副作用的先后"是两类最容易漏的测试点——对应到 Ztt 就是索引类操作数的低位掩码和 §6.1.1 的校验顺序；
(4) 没有符号执行时，只能用值策略 + 人工分析代替求解器。

### 3.2 Riese, Herdt, Große, Drechsler. Metamorphic Testing for Processor Verification: A RISC-V Case Study at the Instruction Level（VLSI-SoC 2021）

- 为 RV32I 的 37 条指令定义 **95 条蜕变关系**（MR）和对应的蜕变测试用例（MTC），例如：加法交换律/结合律、`slt` 的反对称性、三角不等式
  `|a|+|b| ≥ |a+b|`（用来区分 `bge` 与被变异成的 `ble`——反对称性对两者都成立，区分不了）、德摩根律、移位可加性、
  两个 `lbu` 拼出一个 `lh`、相反偏移的两次跳代数抵消、`bne` 与 `beq` 互斥、load 的高位清零、store 不影响邻接内存。
- 用 **390 个变异**（算术、位逻辑、移位、关系运算符互换，立即数类型替换，源/目的寄存器替换，pc/last_pc 互换，load/store 宽度，符号转换）评估，
  变异得分 100%。每个变异平均要随机执行 3807 次 MTC 才被检出（中位数 27），说明"一个变异只对少数输入暴露差异"。

**对本任务的启示**：(1) 变异得分是现成的质量指标；(2) 输入必须多样化，少数几个固定值杀不死大多数变异；(3) 不依赖参考模型的蜕变关系
恰好适合 Ztt 里"规范留给实现"的部分，是后续工作的方向。

## 4. GPU kernel 的变异方法：KernelMutate / MutaKernel_v2

**KernelMutate: Mutation-Guided Validation of Generated GPU Kernels**（arXiv:2611.15441v1，Ziyuan Li 等，2026-11）及仓库 `ZIYUANLI-star/MutaKernel_v2`：

- **16 个变异算子**，分 4 类并与故障类 1:1 映射（`src/mutengine/fault_classes.py`）：A 经典算术（`arith_replace`、`relop_replace`、`const_perturb`）；
  B 并行语义（`index_replace`、`sync_remove`、`mask_boundary`、`launch_config_mutate`）；C 数值语义（`stab_remove`、`epsilon_modify`、`scale_modify`、
  `init_modify`、`acc_downgrade`、`cast_remove`、`reduction_reorder`）；D 广播与布局（`broadcast_unsafe`、`layout_assume`）。
- **21 个值压力策略**（`src/stress/policy_bank.py`）：保持形状与 dtype，只换数值分布，不依赖对变异体类型的先验知识。
- **流程**：受控变异 → 原有输入作锚点 → 存活体筛选 → 增强搜索 → 每个存活体给出三种结论之一：有 witness（被检出）/ 无法判定 / 等价。

它比 RISC-V 的两项工作更贴近本任务的两点：算子按"错误类型"组织并映射到故障类；用值策略而不是随机数去做增强搜索。
它的对象（CUDA/Triton 源码、张量运算）与指令模拟器差别很大，所以迁移的重点是"算子的含义"而不是实现。

## 5. 本次的方法组合

| 阶段 | 用到的方法 | 来源 | 产出 |
|---|---|---|---|
| P0 环境 | 基线、读回证据 | — | 44 个原有用例 44/44，在原实现上建立参考 |
| P1 类型矩阵 | 规范驱动的值域测试：18 种标准类型 × 舍入 × 饱和，值取特殊值与边界 | Herdt 等引用的规范驱动测试集；Riese 等"输入要多样"的结论 | 4985 例 + 904 探针，2 个 bug |
| P2/P3 变异 | 在 ISS 里按算子注入（MutaKernel_v2 的 16 个算子里用到 14 个，另加 3 个 ISS 特有类），分层判定，值策略增强 | KernelMutate、Herdt 等、Riese 等 | 133 个变异体的结论、4245 个边界用例、witness |
| oracle | 独立黄金模型做精确比较；蜕变关系作为候选 | Riese 等的"避免 oracle 问题"；Herdt 等的"与参考实现比较" | `model/ztt.py` |

## 6. 文献里对各条指令都适用的测试要点（落到 Ztt）

| 要点 | 出处 | Ztt 里的对应 |
|---|---|---|
| 掩码只保留低位：索引、移位量、立即数 | Herdt 等的漏洞 (1)(2) | `mpack`/`munpack` 槽位、广播下标、`mmove` 位置：都要测高位被忽略和恰好越界 |
| 关系运算符的边界（差一） | Jia & Harman 的关系算子；Herdt 的 M8 | 舍入平局（x.5 及两侧一个 ulp）、`>= N` 与 `> N`、跨度检查 |
| trap 之前不能有副作用 | Herdt 的漏洞 (3)、M9 | §6.1.1 的校验顺序：UN 先于 Illegal Instruction；§6.1.2 的原子写回 |
| 一个变异只对少数输入暴露 | Riese 等的统计 | 每条指令按 21 个策略各出一组值，而不是只用 0/1/最大值 |
| 精度降级 | KernelMutate 的 C 类算子 | `mconv` 的双重舍入（BUG-002 的机理）；Int128 → 浮点的舍入路径 |
| 布局与广播假设 | KernelMutate 的 D 类算子 | packed/wide 的元素位序、宽元素高低半、列/行广播的下标 |
