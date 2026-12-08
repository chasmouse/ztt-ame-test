#!/usr/bin/env python3
"""Turn the mutation campaign records into the tables of the report.

    python3 tools/p3_report.py             # writes docs/03-mutation/p3-mutants.md, prints the headline numbers

Sources: mutants/manifest.json (what every mutant is) and results/p3/mutants.json (what the
campaign found, written by runner/mutants.py --stage report).  Numbers printed here are the
ones quoted in docs/05-reports/p3-summary.md.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MUTANTS = ROOT / "mutants" / "manifest.json"
ZH = json.loads((ROOT / "mutants" / "zh.json").read_text(encoding="utf-8"))     # Chinese wording per mutant id
REPORT = ROOT / "results" / "p3" / "mutants.json"
OUT = ROOT / "docs" / "03-mutation" / "p3-mutants.md"


def zh(m):
    """Chinese wording of a mutant (manifest record); the English wording if none is defined."""
    return ZH.get(str(m["id"]), m["what"])

STATUS = {"killed": "被检出", "killed-out-of-scope-only": "只被其他指令的用例检出", "survived": "存活"}
KIND = {"value": "结果值", "flags": "标志位", "unexpected-trap": "非预期 trap", "missing-trap": "应 trap 未 trap",
        "unsupported-status": "UN 状态", "crash/timeout": "模拟器崩溃/超时", "unresolved-setup": "准备阶段异常"}
OPERATOR = {"arith_replace": "arith_replace", "relop_replace": "relop_replace", "const_perturb": "const_perturb",
            "index_replace": "index_replace", "sync_remove": "sync_remove", "mask_boundary": "mask_boundary",
            "launch_config_mutate": "launch_config_mutate", "stab_remove": "stab_remove", "epsilon_modify": "epsilon_modify",
            "scale_modify": "scale_modify", "init_modify": "init_modify", "acc_downgrade": "acc_downgrade",
            "cast_remove": "cast_remove", "reduction_reorder": "reduction_reorder", "broadcast_unsafe": "broadcast_unsafe",
            "layout_assume": "layout_assume", "zt_flags": "zt_flags（Ztt 特有）", "zt_tuple": "zt_tuple（Ztt 特有）",
            "zt_report_order": "zt_report_order（Ztt 特有）"}
INSTRUCTIONS = ["mconv.ew", "mpack.ew.x", "munpack.ew.x", "mmov.m.m", "mmov.m.a", "mmov.a.m",
                "mcolbcast.ew.x", "mrowbcast.ew.x", "mfrintm.ew", "mfrintn.ew", "mfrintp.ew", "mfrintz.ew",
                "mmove8.m.x", "mmove16.m.x", "mmove32.m.x", "mmove64.m.x",
                "mmove8.x.m", "mmove16.x.m", "mmove32.x.m", "mmove64.x.m"]

# Hand-written analysis of every mutant that no specification-level case distinguishes (the
# campaign itself only says "survived").  Each entry: category, reasoning.
DEAD = ("死代码",
        "模拟器的 zttDecodeType 只接受规范表里的 6 种浮点编码（Inf=1、Denorm=1，E4M3 除外）和 6 种整数位宽；"
        "对每一种能被接受的浮点类型 zttIsSoftFloatType 都为真，所以这个“主机 long double”分支永远不会执行")
ANALYSIS = {
    116: DEAD + ("（zttConvertElement 里非 SoftFloat 的浮点↔浮点分支）。",),
    486: DEAD + ("（mfrint 取整的 switch 分支）。",), 487: DEAD + ("（同上）。",),
    488: DEAD + ("（同上）。",), 489: DEAD + ("（同上）。",),
    143: ("平台下不可达", "未对齐的基址无法携带描述符：msettyp 对未对齐的基址直接抛 Illegal Instruction（探针 B1），"
                        "于是 Md[基址] 恒为 0，规则 3（UN）先于规则 4（对齐检查）生效"),
    434: ("平台下不可达", "pack_factor > 4 的只有 Int4/Uint4（8），它们在 asettyp 阶段就被置 UN（P-3），mmov.m.a 的这道门控被遮住"),
    416: ("规范允许的实现选择", "规范 §6.92 只要求“目的 packed、源非 packed”，没有禁止浮点↔整数；原实现比规范更严（P-4），"
                              "接受它并算对并不违规，规范级 oracle 不能要求 UN"),
    425: ("规范允许的实现选择", "同 416，方向相反（§6.138）"),
}


def main() -> int:
    mutants = json.loads(MUTANTS.read_text(encoding="utf-8"))["mutants"]
    report = json.loads(REPORT.read_text(encoding="utf-8"))["mutants"]
    by_id = {m["id"]: m for m in mutants}
    lines = ["# 变异体清单与结论", "",
             "> 由 `tools/p3_report.py` 从 `mutants/manifest.json` 和 `results/p3/mutants.json` 生成，勿手改。"
             "编号即环境变量 `ZTT_MUTANT` 的取值；一个变异体作用在多条指令上时，在每条指令下各出现一行。",
             "", f"共 {len(report)} 个变异体。结论一栏：状态 / 首次被检出的层 / 用例观察到的现象 / 杀手用例。", ""]
    for insn in INSTRUCTIONS:
        rows = [r for r in report if insn in r["scope"]]
        cnt = Counter(r["status"] for r in rows)
        lines += [f"## {insn}（{len(rows)} 个）", "",
                  " / ".join(f"{STATUS[s]} {n}" for s, n in cnt.most_common()), "",
                  "| 编号 | 算子 | 故障类 | 改写 | 结论 |", "|---:|---|---|---|---|"]
        for r in sorted(rows, key=lambda r: r["id"]):
            m, k = by_id[r["id"]], r.get("killed_by") or {}
            what = zh(m) + ("（与其他指令共用）" if len(r["scope"]) > 1 else "")
            if k:
                verdict = (f"{STATUS[r['status']]}，{k['tier']}，{KIND.get(k['kind'], k['kind'])}；"
                           f"`{k['id']}`" + ("" if k.get("in_scope") else "（范围外）"))
            elif r["id"] in ANALYSIS:
                verdict = f"存活——{ANALYSIS[r['id']][0]}"
            else:
                verdict = STATUS[r["status"]]
            lines.append(f"| {r['id']} | {OPERATOR.get(r['operator'], r['operator'])} | {r['fault_class']} | {what} | {verdict} |")
        lines.append("")
    # the mutants no specification-level case tells apart, with the hand-written analysis
    rest = [r for r in report if r["status"] != "killed"]
    lines += [f"## 没有被任何用例检出的 {len(rest)} 个变异体", "",
              "| 编号 | 算子 | 改写 | 战役结论 | 分析 |", "|---:|---|---|---|---|"]
    for r in sorted(rest, key=lambda r: r["id"]):
        m = by_id[r["id"]]
        a = ANALYSIS.get(r["id"])
        conclusion, why = STATUS[r["status"]], ("".join(a[1:]) if a else "（待分析）")
        lines.append(f"| {r['id']} | {OPERATOR.get(r['operator'], r['operator'])} | {zh(m)} | {conclusion} | {why} |")
    lines.append("")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # headline numbers
    st = Counter(r["status"] for r in report)
    tier = Counter((r.get("killed_by") or {}).get("tier", "-") for r in report if r["status"] == "killed")
    kinds = Counter((r.get("killed_by") or {}).get("kind") for r in report if r["status"] == "killed")
    print(f"mutants: {len(report)}  " + "  ".join(f"{STATUS[s]}={n}" for s, n in st.most_common()))
    print("first killed at tier:", dict(sorted(tier.items())))
    print("observed by the killing case:", dict(kinds.most_common()))
    equiv = Counter(ANALYSIS[r["id"]][0] for r in report if r["status"] == "survived" and r["id"] in ANALYSIS)
    unanalysed = [r["id"] for r in report if r["status"] == "survived" and r["id"] not in ANALYSIS]
    print("survivors by analysis:", dict(equiv), "| not analysed:", unanalysed)
    print(f"mutation score: {st['killed']} / {len(report)} = {st['killed'] / len(report) if report else 0:.3f}")
    per = defaultdict(Counter)
    for r in report:
        for i in r["scope"]:
            per[i][r["status"]] += 1
    for i in INSTRUCTIONS:
        c = per[i]
        print(f"  {i:15} in scope={sum(c.values()):3}  " + "  ".join(f"{s}={n}" for s, n in c.most_common()))
    print("written", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
