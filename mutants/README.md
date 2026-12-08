# 变异测试（P3）：把 MutaKernel_v2 / KernelMutate 的方法迁移到 Ztt 指令模拟器

> 日期：2026-12-07　对象：AME_gem5（gem5 25.1.1.1-dev）里 R2 的 20 条指令
> 结果报告：`docs/05-reports/p3-summary.md`　方法细节：`docs/03-mutation/p3-method.md`　变异体清单：`manifest.json`

## 1. 做这件事的目的

P1 的数据类型矩阵回答了“每种类型组合的结果对不对”，回答不了另一个问题：**现有用例到底有多强的检出能力？**
把一个实现故意改错（变异体），如果所有用例都仍然通过，说明用例在这一点上是盲的。变异测试就是用这种方式给用例“体检”，
再按发现出来的盲区补用例。本次的输入用例有：用户原有的 44 个直接用例（R2 的 20 条指令；T0）、P1 的 5889 个（T1/T2）、
按 21 个值策略新生成的 3662 个边界用例（T3），加上第一轮之后按存活体补的 583 个。

## 2. 方法来源

| 来源 | 用到的部分 | 没有搬过来的部分 |
|---|---|---|
| **KernelMutate**（arXiv:2611.15441，Ziyuan Li 等，2026-11）/ 仓库 **MutaKernel_v2** `ZIYUANLI-star/MutaKernel_v2` | 16 个变异算子及其到 4 个故障类的 1:1 映射（`src/mutengine/fault_classes.py`）；21 个值压力策略（`src/stress/policy_bank.py`）；流程：受控变异 → 用原有输入做锚点 → 存活体筛选 → 增强搜索 → 三种结论（有 witness 被检出 / 无法判定 / 等价） | CUDA/Triton 源码解析、LLM 修复、KernelBench 容差 oracle、replacement study |
| **Herdt 等，Mutation-based Compliance Testing for RISC-V**（ASP-DAC'21） | 在参考 ISS 的执行单元里注入变异；9 个 RISC-V 变异类 M1–M9 的思路（屏蔽寄存器/立即数位、替换常量/寄存器/一元/二元运算、把 trap 检查挪到执行之后）；判定标准 = 寄存器、内存、PC 的输出与参考 ISS 不同 | 用 angr 做符号执行求解 |
| **Riese 等，Metamorphic Testing for Processor Verification**（VLSI-SoC 2021） | 用变异得分衡量测试质量；"一个变异只对一小部分输入暴露差异，所以要随机化/多样化输入"的结论 | 蜕变关系框架（记为后续工作，见 `docs/03-mutation/p3-method.md` 第 7 节） |

## 3. 算子怎样迁移到指令语义上

MutaKernel_v2 的算子作用在 GPU kernel 的源码上。这里把它们改写成**对模拟器里指令实现的一次受控改写**：
每个算子保留原来的"错误类型"（故障类），改写对象换成 Ztt 指令里对应的结构。

| 类别 | 算子 → 故障类 | 在 GPU kernel 里 | 在 Ztt 指令实现里（例子） |
|---|---|---|---|
| A 经典算术 | `arith_replace` → F-ARITH | 把 `+` 换成 `-`、`*` 换成 `/` | 舍入方向互换（481–484：mfrintm 向上取整）、floor 换成 ceil（486–489）、舍入增量判定取反（122）、零扩展变成符号扩展（556–558） |
| | `relop_replace` → F-RELOP | `<` 换成 `<=`、`==` 换成 `!=` | 平局判定的 `>=`/`>` 互换（111/112/121/124）、RDN/RTZ 退化成截断（114/123）、越界检查 `>= len` 变 `> len`（504）、跨度检查差一（432） |
| | `const_perturb` → F-CONST | 常量 +1 / 取反 | 槽位索引 +1（410/420）、Inf 转整数得 0（108）、RNE 平局取向奇数（113）、RNO 对每个不精确值都进位（125） |
| B 并行语义 | `index_replace` → F-IDX | 循环下标互换、线程下标用错 | 方块/元素下标转置（162/163/462/463）、槽位 `s^1`（164）、源寄存器读成目的寄存器（460）、提交时寄存器整体下移一位（153）、元素下标与邻居互换（524+k/544+k）、列/行下标差一（500/502）、累加器逆序（430/439/442） |
| | `sync_remove` → F-SYNC | 删掉 `__syncthreads()` | 不报告 `amestatus.UN`（151）：本该“什么都不写并报 UN”的组合被悄悄执行 |
| | `mask_boundary` → F-BOUND | 掩码边界差一 | 位置取模差一（520+k/540+k）、索引不掩码（411/421）、广播下标只取低两位（505）、跨度上界差一（145）、对齐检查被删（143） |
| | `launch_config_mutate` → F-LAUNCH | block/grid 维度改错（少处理一部分元素） | 只处理第一个方块 / 只写基址寄存器（461/464/431/436/441/152）、只搬一半的位（532+k/552+k）、宽操作数只用组内第一个寄存器（144）、组大小差一（142）、物理寄存器大小的比例因子算错（146） |
| C 数值语义 | `stab_remove` → F-STAB | 去掉数值稳定项 | NaN 不规范化、payload 透传（128）、mfrint 不取整直接透传（485） |
| | `epsilon_modify` → F-EPS | 改动 epsilon 常量 | 舍入平局阈值偏移一个单位（118）/ 2^-40 ulp（119） |
| | `scale_modify` → F-SCALE | 改动缩放因子 | 每个寄存器装的方块数减半（141） |
| | `acc_downgrade` → F-PREC-ACC | 累加精度降级 | FP64→FP16 经 FP32 双重舍入（127，即 BUG-002 的机理） |
| | `cast_remove` → F-CAST | 去掉类型转换 | 不转换直接拷贝位（101/102/413/422）、舍入模式被忽略（126/131/132）、饱和被忽略（105）、有符号位翻转（134） |
| D 广播与布局 | `broadcast_unsafe` → F-BCAST | 不安全的广播 | 广播退化成拷贝（501/503） |
| | `layout_assume` → F-LAYOUT | 假定张量连续 | 元素位序反转（161、528+k、548+k）、宽元素高低半互换（165） |
| Ztt 特有 | `zt_flags` → F-FLAG | —（GPU kernel 没有粘滞标志） | NV/NX/SAT 漏置或滥置（106/107/109/110/116/129/130） |
| | `zt_tuple` → F-TUPLE | — | 不支持的类型元组被接受（描述符保留位 135–137；mpack 414–416；munpack 423–425；mmov 433/434/437/438/440；bcast 506/507） |
| | `zt_report_order` → F-ORDER | Herdt 的 M9（trap 检查挪到执行之后） | 该报 UN 的组合改抛 Illegal Instruction（417/426）；配套的规范 6.1.1 顺序用例（规则 3 先于规则 4） |

16 个算子里用到 14 个。`init_modify`（累加器初值用 0）和 `reduction_reorder`（归约换序）改写的是归约运算里的累加种子和求和顺序，
R2 的 20 条指令没有带种子累加的归约（`mmov` 只搬动累加器），这两个算子没有对应的改写点。

Herdt 的 M1（屏蔽源寄存器的一个位）对应 `mask_boundary` 与 `layout_assume` 里的位级改写，以及描述符里符号位/饱和位/保留位的翻转
（133/134/135/137）；M4（替换 load/store 宽度）对应 `mmove{8,16,32,64}` 族的“只搬一半的位”；M5（替换寄存器）对应 460/442/430/439。

## 4. 21 个值策略怎样迁移

策略只换数值、不换形状和 dtype（`policy_bank.py` 的 `_apply_to_tensor`）。这里同样只换**一种数据类型的原始元素值**，操作数形状和类型元组不变；
整数类型取对应的整数边界值；索引类操作数（槽位、广播下标、`mmove` 位置）取规范的边界值。逐条对应表见 `docs/03-mutation/p3-method.md` 第 4 节。

## 5. 流程与判定

```
apply_mutants.py ──► 复制的源码树 ~/ztt-gem5-mut ──► 编译一次（133 个变异体共用一个二进制）
                                                                   │  ZTT_MUTANT=<id> 选择变异体，不设 = 原行为
     基线：不激活变异体跑全部 10178 个用例（44 + 5889 + 3662 + 583）
                                                                   │
     战役（每个变异体依次经过，第一个出现"作用范围内指令的失败用例"的层即止）
       T0 锚点    用户原有的 44 个直接用例（R2 的 20 条指令；全部指令都跑，用来观察范围外的失败）
       T1 筛选    每条作用指令 ≤ 32 个 P1 用例，按类型元组均匀抽取
       T2 全量    作用指令的全部 P1 用例（数据类型矩阵 + mfrint 标志探针）
       T3 值策略  4245 个边界/值策略用例（规范级 oracle）
     sweep：对仍存活的变异体跑完作用范围内的全部用例；own：补全"每条指令自己的用例能否检出"
                                                                   │
     witness：把检出用例带执行轨迹重跑一遍，保留 case.json / case.S / probe.dis / run.log / target.log
```

判定规则：

- 一个用例能检出变异体，前提是它在基线上 PASS。例外是 P1 里“模拟器置 UN、目的不变”的 506 个探针：按 P1 口径它们的结果是预期的，
  只是以基线签名（判定 + 不符项 + trap）为准，签名变了才算被检出。已知 BUG-001/BUG-002 的用例不参与判杀。
- **作用范围内**的检出：失败用例的目标指令在该变异体的作用指令列表里。范围外的失败单独记录——它说明公共辅助函数或读回路径变了，
  但不能说明这条指令自己的用例足够强。
- 结论两类：**被检出**（有 witness）；**存活**（没有任何用例能区分，逐个分析：死代码 / 在平台 profile 下不可达 / 规范允许的实现选择 / 真实的测试盲区）。

## 6. 文件

| 文件 | 内容 |
|---|---|
| `apply_mutants.py` | 全部变异点（88 处文本替换 → 133 个变异体），每处含算子、故障类、作用指令、说明；`--check` 只核对锚点，带括号配平检查（只能在未打补丁的原树上跑） |
| `manifest.json` | 每个变异体一条记录：id、算子、故障类、作用指令、改写说明、所在文件 |
| （不在仓库里） | 模拟器的 4 个原始 `.isa` 文件和实际应用的 diff 含模拟器源码，不公开；`--check` 针对源码树里未改动的这 4 个文件，diff 可用 `diff -u` 在原树和打补丁后的树之间得到 |
| `../gen/p3_stress.py` | 生成 3662 个值策略/边界用例（`cases/p3-stress/`） |
| `../gen/p3_extra.py` | 第一轮之后按存活体补的 583 个用例（`cases/p3-extra/`）：描述符编码扫描、Int128 → 浮点的平局值、FP64 → FP16 平局附近 |
| `../runner/mutants.py` | 战役驱动：`--stage baseline`、`campaign`、`own`（补全"每条指令自己的用例检出多少"）、`witness`、`report` |
| `../runner/p3_all.sh` | 按顺序跑完全部阶段（每个阶段都可断点续跑） |
| `../tools/p3_report.py` | 生成 `docs/03-mutation/p3-mutants.md`（逐条指令的变异体清单与结论） |
| `../tools/p3_export_tsv.py` | 导出三张汇总表（供测试记录使用） |
| `../runner/mut_batch.py` | 容器内的并行执行器（每个 (变异体, 用例) 一条记录） |
| `../runner/mut_host.sh` | 主机侧启动器 |
| `../results/p3/` | `baseline.jsonl`、`campaign.jsonl`、`mutants.json`、`summary.tsv`、`by-instruction.tsv`、`witness/<id>/` |

## 7. 复现

```bash
cd ~/ztt-ame-test
python3 mutants/apply_mutants.py --check ~/ztt-gem5-mut && python3 mutants/apply_mutants.py ~/ztt-gem5-mut
docker exec -u $(id -u):$(id -g) -e HOME=/tmp ztt-env bash ~/ztt-gem5-mut/build/ztt-build.sh 16     # 首次约 50 分钟（无签名数据库，全量）；之后改 .isa 的增量约 10 分钟
python3 gen/p3_stress.py
bash runner/mut_host.sh --stage baseline -j 24      # 10178 例，约 15 分钟
bash runner/mut_host.sh --stage campaign -j 16      # 可断点续跑；--tiers T0 可只跑一层
bash runner/mut_host.sh --stage witness -j 16
bash runner/mut_host.sh --stage report
ZTT_MUTANT=101 bash runner/run_host.sh --out results/p3-one cases/p3-stress/mconv.ew/near_epsilon-fp64-to-fp32.json   # 手跑单个变异体
```

## 8. 实现上踩过的坑

| 现象 | 原因 | 处理 |
|---|---|---|
| `magnitude & 1` 放进三元运算符编译失败 | 它是 boost 多精度表达式，和 `bool` 不能隐式互转 | 宏把变异分支 `static_cast` 成原分支的类型；该处改成显式比较 |
| 一串 "expected `)`" 报错 | 113 号替换少写了一个右括号（原行是三层括号结尾） | 修正，并给脚本加括号配平检查 |
| `static_cast` 到 `std::nullptr_t` 失败 | gem5 里 `NoFault` 就是 `nullptr` | 两个分支都写成 `Fault(...)` |
| 链接时报找不到 `-lpng` | 镜像里只有运行库 `libpng16.so.16`，继承来的配置缓存却启用了 PNG | 在自己的目录建 `libpng.so` 链接名，经 `LIBRARY_PATH` 传给链接器（`build/ztt-build.sh`） |
| scons 要全量重编 | 源码树里没有 `.sconsign` 签名数据库 | 接受全量；之后的增量只需重编 3 个译码相关编译单元 + 链接（约 10 分钟） |
| `.isa` 模板里出现语法错误 | gem5 的 ISA 解析器把 `{{ … }}` 当作到第一个 `}}` 为止的代码字面量，`output` 块里的 `%` 有模板含义 | 替换文本不引入 `{{`/`}}`；格式函数体里的参数元组不用花括号；`'''` 字符串里的字面 `%` 写成 `%%` |
| 基线里成片的 HARNESS_ERROR（编译/启动失败） | 测试还在跑的时候我并行重新链接了模拟器二进制，那几分钟里启动的进程拿到的是没写完的可执行文件 | 清掉这些记录，在最终的二进制上重跑；之后不再在测试期间重编译 |
| 一个边界用例的标志与模型不符 | 黄金模型在"±Inf 转到无无穷的 E4M3"时给 0 标志，规范 §6.2.3 要求 OF+NX；P1 的矩阵用例把标志 OR 在一起，被其他溢出值掩盖了 | 修正模型并加自检；重生成 P1 用例确认内容不变 |
| 边界用例自己出错（trap 用例没给目的寄存器设类型、Int4 当累加器、把"方块数"当成"寄存器数"） | 构造疏忽；另外宽类型的未对齐基址连 `msettyp` 都会被拒，所以"对齐检查"在能构造的范围内不可达 | 逐条用原二进制做定点探针分清责任方后修正生成器 |
