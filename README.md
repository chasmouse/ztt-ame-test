# ztt-ame-test

RISC-V Ztt (AME) v0.6 instruction correctness tests: the 20 instructions of round R2.

SUT: AME_gem5 `gem5.opt` (25.1.1.1-dev, built 2026-11-18, Ztt v0.6).
Oracle: an independent Python golden model (`model/ztt.py`, pure integer
arithmetic, no shared floating-point code with the simulator), compared bit by
bit with what the guest program reads back. Metamorphic relations and a
comparison with a compiler lowering route (Buddy-MLIR) are planned, not done
(see Status).

Starting point: the tester's 44 direct-instruction cases for these instructions,
which live in the test guide that accompanies the simulator and are referenced
by path. The data-type matrix, the boundary cases and the mutation campaign
were built around them.

## Method and references

The test method was modelled on the **MutaKernel_v2** repository and its paper,
**KernelMutate**: their mutation method was transferred from generated GPU kernels
to the instruction-set simulator, and two RISC-V instruction-level papers supplied
the framing for instruction tests. What was taken from each source, item by item,
is in [docs/01-literature/instruction-test-methods.md](docs/01-literature/instruction-test-methods.md).

| Source | What this repository took from it |
|---|---|
| [ZIYUANLI-star/MutaKernel_v2](https://github.com/ZIYUANLI-star/MutaKernel_v2) (GitHub) | its mutation operators and their fault classes (`src/mutengine/fault_classes.py`): 14 of the 16 are used here, with the same names and the same fault classes (the other two, `init_modify` and `reduction_reorder`, have no counterpart in these instructions); all 21 of its value stress policies (`src/stress/policy_bank.py`), with the same names; the campaign flow: controlled mutation, original inputs as anchors, survivor screening, then witness / undecidable / equivalent |
| Ziyuan Li, Zihe Song, Shuxiao Xie, Mingfang Ji, Xiaofang Qi, Wei Yang, Tao Xie. *KernelMutate: Mutation-Guided Validation of Generated GPU Kernels*. [arXiv:2611.15441](https://arxiv.org/abs/2611.15441), 2026 | the paper behind the repository: operator families, fault classes, evaluation by mutation score |
| Vladimir Herdt, Sören Tempel, Daniel Große, Rolf Drechsler. *Mutation-based Compliance Testing for RISC-V*. ASP-DAC 2021 ([IEEE Xplore](https://ieeexplore.ieee.org/document/9371520)) | injecting mutations into the reference simulator and judging every mutant against the reference implementation; its nine mutation classes as a template for defining operators on ISA structures |
| Frank Riese, Vladimir Herdt, Daniel Große, Rolf Drechsler. *Metamorphic Testing for Processor Verification: A RISC-V Case Study at the Instruction Level*. VLSI-SoC 2021 ([IEEE Xplore](https://ieeexplore.ieee.org/document/9606997)) | the mutation score as the quality metric; the finding that a mutation is exposed by few inputs only, hence diverse inputs |

The parts of MutaKernel_v2 that have no counterpart here were not used: its CUDA/Triton
source parsing, LLM repair, tolerance oracles and KernelBench benchmarks. The operators and
value policies were re-implemented for the instruction semantics of the simulator
(`mutants/apply_mutants.py`, `gen/p3_stress.py`); this repository contains no code from
MutaKernel_v2. Three operator classes were added for things an instruction-set simulator has and a
GPU kernel does not: sticky flags, datatype-tuple gating and report order.

## Layout

| Dir | Content |
|---|---|
| `docs/01-literature/` | survey of instruction-test methods and what was taken from each source |
| `docs/02-test-plans/` | boundary plan and results per instruction |
| `docs/03-mutation/` | method transfer (operators, value policies, oracles), per-mutant verdicts |
| `docs/04-bugs/` | one record per bug |
| `docs/05-reports/` | phase reports, dtype matrix |
| `model/` | golden model (`ztt.py`) and its self-check (`test_ztt.py`) |
| `gen/` | case generators (value sets, dtype tuples, value policies, descriptor sweep) |
| `cases/` | generated case JSON files + manifests |
| `mutants/` | injection script, manifest, Chinese wording of every mutant |
| `runner/` | build / run / collect, mutation campaign driver |
| `tools/` | report generators, exports, build timing |
| `results/` | `results.jsonl` per run (+ per-case evidence unless `--light`), campaign records, witnesses |

## Quick start (on the server that hosts AME_gem5)

Everything runs inside the `ztt-env` container (the host lacks the gem5
runtime libraries and the bare-metal riscv toolchain). See
[docs/05-reports/p0-environment.md](docs/05-reports/p0-environment.md) for how
the container was created.

```bash
cd ~/ztt-ame-test
python3 -m unittest model.test_ztt                      # oracle self-check (25 tests)
bash runner/run_host.sh --all-existing --out results/p0-baseline -j 8   # regression of the original cases, ~16 s
bash runner/run_host.sh --manifest cases/p1/manifest.jsonl --out results/p1 -j 12 --light   # P1 matrix, 4985 cases
bash runner/evidence.sh results/bugs mconv.ew/BUG-002-mconv-i128-fp32-rtz                 # read-back evidence of one case
bash runner/p3_all.sh                                   # P3 mutation campaign on the mutated build, ~2 h
python3 tools/p3_report.py                               # docs/03-mutation/p3-mutants.md
```

`--light` keeps only the structured record (`results.jsonl`: verdict, target
trace, read-back values, mismatches); without it the harness artifacts
(disassembly, exec trace, logs) are kept per case.

## Conventions

- Paths are written relative to the home directory of the machine that ran the
  tests, in the documentation and in every recorded file: `~/ztt-ame-test` is
  this repository, and the test guide (`~/AME_Dialect_*`), the simulator tree
  (`~/AME_gem5-ztt-v0.6-dev`) and its mutated copy (`~/ztt-gem5-mut`) are its
  siblings. The scripts find them that way; `ZTT_LAB`, `AME_GEM5` and
  `GEM5_BIN` override the individual paths.
- The simulator's source code is not part of the repository. The four original
  `.isa` files and the diff that `mutants/apply_mutants.py` applies to them are
  kept outside; the script itself carries only the one-line anchors it needs to
  place the mutation points, and the specification text is not included either.

## Status

- [x] P0 prep: repo, golden model, runner, baseline (44/44 PASS), build timing — [report](docs/05-reports/p0-environment.md)
- [x] P1 data-type coverage: 18 datatypes x 12 typed instructions, 4985 cases + 904 flag probes — [report](docs/05-reports/p1-summary.md), [matrix](docs/05-reports/p1-dtype-matrix.md)
- [x] P2 boundary coverage: 4245 boundary / value-policy cases for all 20 instructions — [plan and results](docs/02-test-plans/p3-boundary-coverage.md)
- [x] P3 mutation testing (operators and value policies of MutaKernel_v2 / KernelMutate, see Method and references): 133 mutants, 124 detected, 9 that no test can distinguish (dead code, unreachable under the platform profile, or an implementation choice the specification allows) — [report](docs/05-reports/p3-summary.md), [method](docs/03-mutation/p3-method.md), [mutants](docs/03-mutation/p3-mutants.md)
- [ ] P4 compiler route
- [ ] P5 summary

### What P3 says about the tests

| Test set | Mutants detected (of 133) |
|---|---:|
| the tester's original 44 cases (20 R2 instructions) | 50 (38 %) |
| + P1 data-type matrix | 97 (73 %) |
| + boundary / value-policy cases | 124 (93 %) |

The original cases are strong on structural faults (index, layout, broadcast) and blind to
flags, casts, datatype-tuple gating, relational boundaries and report order. The original cases
of `mmov.m.m`, `mmov.m.a` and `mmov.a.m` detect no mutant at all.

## Bugs found so far

| ID | Instruction | Summary | Severity |
|---|---|---|---|
| [BUG-001](docs/04-bugs/BUG-001-mfrint-spurious-nx.md) | mfrint{m,n,p,z}.ew | spurious `amefflags.NX` for every non-integral input (values correct) | medium-low |
| [BUG-002](docs/04-bugs/BUG-002-mconv-int128-to-float.md) | mconv.ew | Int128/Uint128 -> FP32/FP64: rounding mode ignored, no NX, 1-ulp error even with RNE | medium-high |

P3 added no new bug: 3925 of the 4245 boundary cases pass on the unmodified simulator, the other
320 fail only because of BUG-001. Observations that are not bugs (unreachable host-float code,
descriptor acceptance exactly as the spec table) are listed in the P3 report, section 6.
