#!/usr/bin/env python3
"""Mutation campaign driver: the MutaKernel_v2 / KernelMutate flow transferred to the
instruction-set simulator.  Runs INSIDE the build container (from the host use
runner/mut_host.sh) against the mutated build selected by AME_GEM5.

    bash runner/mut_host.sh --stage baseline    # every pool case with no mutant selected
    bash runner/mut_host.sh --stage campaign    # tiered run per mutant (resumable)
    bash runner/mut_host.sh --stage witness     # re-run the killing case of each killed mutant, keep artifacts
    bash runner/mut_host.sh --stage report      # results/p3/mutants.json + summary.tsv

Tiers - the first tier in which a case of an in-scope instruction fails wins:
    T0  anchor    the tester's own direct cases (my-records/<instruction>/*.json of the 20 R2 instructions, 44)
    T1  screen    <= 32 P1 data-type cases per in-scope instruction, stratified over datatype tuples
    T2  full      the P1 cases (data-type matrix + mfrint flag probes) of the in-scope instructions; a mutant
                  that touches several instructions gets at most 800 runs in this tier, spread over them
    T3  stress    cases generated from the 21 value policies of MutaKernel_v2 and from the index /
                  register-span boundaries of the specification (cases/p3-stress, specification-level oracles);
                  at most 1600 runs per mutant

Rules
  * a case is a valid killer only if it PASSes on the unmutated build (baseline stage);
  * a kill is *in scope* when the failing case's target instruction is one of the mutant's
    scope instructions; failures of other instructions are recorded separately (they show that
    a shared helper or the read-back path changed, not that the instruction's own tests are
    strong enough);
  * T0 always runs all 44 anchors so that out-of-scope kills are observed;
  * survivors of T3 are analysed by hand (dead code, unreachable under the platform
    profile, an implementation choice the specification allows, or a genuine test gap).

Outputs (results/p3/): baseline.jsonl, campaign.jsonl (one record per run), mutants.json,
summary.tsv, witness/<mutant>/ (artifacts of the killing run).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import run as base  # noqa: E402  (existing_cases, case_id, guide_lab)
import mut_batch  # noqa: E402  (run_one)

OUT = ROOT / "results" / "p3"
TIERS = ("T0", "T1", "T2", "T3")
LIMITS = {"T1": 32, "T2": 800, "T3": 10 ** 9}                        # cases per instruction
# a mutant that touches several instructions would otherwise run its full budget on each of them
BUDGET = {"T2": 800, "T3": 1600}                       # runs per mutant, shared out over its scope
MINIMUM = {"T2": 32, "T3": 48}
SCRATCH = OUT / "scratch"


# --------------------------------------------------------------------------- pools
def load_pools() -> dict:
    pools = {"T0": [], "P1": [], "P3": []}
    for path in base.existing_cases():
        cid = base.case_id(path)
        pools["T0"].append({"id": cid, "case": str(path), "instruction": cid.split("/")[0],
                            "family": "anchor", "klass": "", "tuple": ""})
    for name, key in (("cases/p1/manifest.jsonl", "P1"), ("cases/p1-flags/manifest.jsonl", "P1"),
                      ("cases/p3-stress/manifest.jsonl", "P3"), ("cases/p3-extra/manifest.jsonl", "P3")):
        path = ROOT / name
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                m = json.loads(line)
                pools[key].append({"id": m["id"], "case": str(ROOT / m["path"]), "instruction": m["id"].split("/")[0],
                                   "family": m.get("family", ""), "klass": m.get("class", ""),
                                   "tuple": m.get("tuple", ""), "policy": m.get("policy", "")})
    for key in ("T0", "P1", "P3"):
        by = defaultdict(list)
        for c in pools[key]:
            by[c["instruction"]].append(c)
        pools[key + "_by"] = dict(by)
    return pools


def select(cases: list, limit: int) -> list:
    """Evenly spaced sample over the cases sorted by (class, datatype tuple, id)."""
    if len(cases) <= limit:
        return sorted(cases, key=lambda c: (c["klass"], c["tuple"], c["id"]))
    order = sorted(cases, key=lambda c: (c["klass"], c["tuple"], c["id"]))
    step = (len(order) - 1) / (limit - 1)
    return [order[i] for i in sorted({round(k * step) for k in range(limit)})]


def tier_cases(tier: str, mutant: dict, pools: dict) -> list:
    if tier == "T0":
        return pools["T0"]
    limit = LIMITS[tier]
    if tier in BUDGET and len(mutant["scope"]) > 1:                 # keep the whole tier within one budget
        limit = max(MINIMUM[tier], BUDGET[tier] // len(mutant["scope"]))
    if tier == "T3":                               # stress cases with a specification-level oracle
        by = pools["P3_by"]
        return [c for insn in mutant["scope"]
                for c in select([x for x in by.get(insn, []) if x["klass"] != "F"], limit)]
    by = pools["P1_by"]
    return [c for insn in mutant["scope"] for c in select(by.get(insn, []), limit)]


# --------------------------------------------------------------------------- engine
def load_jsonl(path: Path) -> list:
    """Records of a JSONL file; a truncated last line (interrupted writer) is skipped."""
    out, bad = [], 0
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                bad += 1
    if bad:
        print(f"warning: {bad} unreadable line(s) in {path.name} skipped")
    return out


def run_many(items: list, out_file: Path, jobs: int) -> list:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    try:
        os.nice(5)
    except OSError:
        pass
    results, started = [], time.time()
    lock = __import__("threading").Lock()
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool, out_file.open("a", encoding="utf-8") as stream:
        futures = [pool.submit(mut_batch.run_one, it, SCRATCH) for it in items]
        for done, future in enumerate(concurrent.futures.as_completed(futures), 1):
            r = future.result()
            results.append(r)
            with lock:
                stream.write(json.dumps(r, ensure_ascii=False) + "\n")
                stream.flush()
            if done % 250 == 0 or done == len(items):
                print(f"  {done}/{len(items)}  {time.time() - started:6.0f}s  "
                      f"non-PASS={sum(x['verdict'] != 'PASS' for x in results)}", flush=True)
    return results


def detail(r: dict) -> str:
    if r["mismatches"]:
        m = r["mismatches"][0]
        return f"{m['name']}[{m['index']}] expected={m['expected']} actual={m['actual']}"
    if r["traps"]:
        t = r["traps"][0]
        return f"trap mcause={t['mcause']} mepc={t['mepc']} mtval={t['mtval']}"
    for line in r["guest"]:
        if line.startswith("FAIL"):
            return line
    for line in r.get("log_tail", []):
        if line.strip():
            return line.strip()[:120]
    return r["verdict"]


def kind(r: dict) -> str:
    """What the killing case observed."""
    if r["verdict"] == "TRAP":
        return "unexpected-trap"
    if any("expected trap did not occur" in l for l in r["guest"]):
        return "missing-trap"
    names = {m["name"] for m in r["mismatches"]}
    if names and names <= {"amefflags", "amexsat"}:
        return "flags"
    if names == {"amestatus"}:
        return "unsupported-status"
    if r["verdict"] == "HARNESS_ERROR":
        return "crash/timeout"
    if r["verdict"] == "UNRESOLVED":
        return "unresolved-setup"
    return "value"


# --------------------------------------------------------------------------- stages
def stage_baseline(pools: dict, jobs: int) -> None:
    done = {r["id"] for r in load_jsonl(OUT / "baseline.jsonl")}
    items = [dict(c, mutant=None, tier="base") for key in ("T0", "P1", "P3") for c in pools[key] if c["id"] not in done]
    print(f"baseline: {len(items)} cases to run ({len(done)} already recorded)")
    if items:
        run_many(items, OUT / "baseline.jsonl", jobs)
    recs = load_jsonl(OUT / "baseline.jsonl")
    counts = defaultdict(lambda: defaultdict(int))
    for r in recs:
        counts[r["instruction"]][r["verdict"]] += 1
    for insn in sorted(counts):
        print(f"  {insn:15} " + "  ".join(f"{k}={v}" for k, v in sorted(counts[insn].items())))


def sig(r: dict) -> tuple:
    """Observable outcome of one run: verdict, first mismatches, traps."""
    return (r["verdict"], tuple((m["name"], m["index"], m["expected"], m["actual"]) for m in r["mismatches"]),
            tuple((t["mcause"], t["mepc"]) for t in r["traps"]))


def load_probes() -> dict:
    """Baseline signatures of the P1 'accepted-or-UN' probes on which the simulator reports
    amestatus.UN (the harness prints FAIL, but under the P1 rules UN + untouched destination is
    the expected outcome).  Such a probe kills a mutant when its outcome changes, e.g. when an
    unsupported tuple is silently accepted."""
    return {r["id"]: sig(r) for r in load_jsonl(OUT / "baseline.jsonl")
            if r["verdict"] == "FAIL" and r["mismatches"] and r["mismatches"][0]["name"] == "amestatus"
            and r["mismatches"][0]["expected"] == "0x0" and r["mismatches"][0]["actual"] == "0x1"}


def failing(r: dict, probes: dict) -> bool:
    if r["verdict"] == "PASS":
        return False
    return r["id"] not in probes or sig(r) != probes[r["id"]]


def stage_campaign(mutants: list, pools: dict, jobs: int, tiers=TIERS) -> None:
    baseline = {r["id"]: r["verdict"] for r in load_jsonl(OUT / "baseline.jsonl")}
    probes = load_probes()
    valid = {i for i, v in baseline.items() if v == "PASS"} | set(probes)
    campaign = load_jsonl(OUT / "campaign.jsonl")
    done = {(r["mutant"], r["tier"], r["id"]) for r in campaign}
    killed = {m["id"] for m in summarize(mutants, campaign, probes) if m["status"] == "killed"}
    alive = [m for m in mutants if m["id"] not in killed]
    print(f"campaign: {len(mutants)} mutants, {len(alive)} not yet killed in scope, {len(campaign)} runs recorded, "
          f"{len(valid)} valid cases ({len(probes)} of them UN probes judged by their baseline signature)")
    for tier in tiers:
        todo = []
        for m in alive:
            for c in tier_cases(tier, m, pools):
                if c["id"] in valid and (m["id"], tier, c["id"]) not in done:
                    todo.append(dict(c, mutant=m["id"], tier=tier))
        print(f"{tier}: {len(todo)} runs for {len(alive)} mutants")
        if todo:
            new = run_many(todo, OUT / "campaign.jsonl", jobs)
            done |= {(r["mutant"], r["tier"], r["id"]) for r in new}
            campaign += new
        killed_now = {m["id"] for m in summarize(alive, campaign, probes) if m["status"] == "killed"}
        alive = [m for m in alive if m["id"] not in killed_now]
        print(f"{tier}: killed in scope {len(killed_now)}, remaining {len(alive)}")
        if not alive:
            break


def stage_witness(mutants: list, jobs: int) -> None:
    report = summarize(mutants, load_jsonl(OUT / "campaign.jsonl"), load_probes())
    items = []
    for m in report:
        if m["killed_by"]:
            items.append(dict(m["killed_by_record"], mutant=m["id"], tier=m["killed_by"]["tier"]))
    print(f"witness: {len(items)} killing runs to re-run with artifacts")
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs // 2)) as pool:
        futures = [pool.submit(witness_one, it) for it in items]
        for f in concurrent.futures.as_completed(futures):
            results.append(f.result())
    (OUT / "witness.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sorted(results, key=lambda r: r["mutant"])),
                                       encoding="utf-8")
    bad = [r for r in results if r["verdict"] == "PASS"]
    print(f"witness: {len(results) - len(bad)} reproduced, {len(bad)} did not reproduce (PASS on re-run)")


def witness_one(it: dict) -> dict:
    """Re-run one killing case with the execution trace and keep every artifact."""
    work = OUT / "witness" / f"{it['mutant']:04d}"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    env = dict(os.environ, AME_GEM5=base.AME_GEM5, ZTT_RESULTS=str(work), ZTT_TRACE="1",
               ZTT_TIMEOUT=os.environ.get("ZTT_TIMEOUT", "60s"), ZTT_MUTANT=str(it["mutant"]))
    proc = subprocess.run(["bash", str(base.guide_lab() / "run.sh"), "case", str(base.expand(it["case"]))],
                          capture_output=True, text=True, timeout=300, env=env, cwd=str(work))
    log = proc.stdout + proc.stderr
    artifacts = next((l.split(" ", 1)[1] for l in log.splitlines() if l.startswith("Artifacts: ")), None)
    if artifacts:
        final = Path(artifacts).parent / "case"
        Path(artifacts).rename(final)
        (final / "harness.log").write_text(log, encoding="utf-8")
        artifacts = str(final)
    r = base.parse_log(log, artifacts, proc.returncode)
    if artifacts:                               # keep the readable evidence, drop the bulky simulator output:
        final = Path(artifacts)                 # target.log already holds the trace lines of the target instruction
        shutil.rmtree(final / "m5out", ignore_errors=True)
        for name in ("probe.elf",):
            (final / name).unlink(missing_ok=True)
    return {"mutant": it["mutant"], "id": it["id"], "instruction": it["instruction"], "tier": it["tier"],
            "verdict": r["verdict"], "mismatches": r["mismatches"][:3], "traps": r["traps"][:1],
            "guest": r["guest"][:12], "mnemonic": r["mnemonic"], "artifacts": artifacts}


def summarize(mutants: list, campaign: list, probes: dict | None = None) -> list:
    probes = probes if probes is not None else load_probes()
    recs = defaultdict(list)
    for r in campaign:
        recs[r["mutant"]].append(r)
    out = []
    for m in mutants:
        rs = sorted(recs.get(m["id"], []), key=lambda r: (TIERS.index(r["tier"]), r["id"]))
        scope = set(m["scope"])
        fails = [r for r in rs if failing(r, probes)]
        in_scope = [r for r in fails if r["instruction"] in scope]
        out_scope = [r for r in fails if r["instruction"] not in scope]
        k = in_scope[0] if in_scope else (out_scope[0] if out_scope else None)
        own = {}                                                     # per instruction: first tier at which one of ITS OWN cases fails
        for r in rs:
            if r["instruction"] in scope and r["instruction"] not in own and failing(r, probes):
                own[r["instruction"]] = r["tier"]
        out.append({
            **m,
            "status": "killed" if in_scope else ("killed-out-of-scope-only" if out_scope else "survived"),
            "killed_by_own": own,
            "killed_by": ({"tier": k["tier"], "id": k["id"], "instruction": k["instruction"], "verdict": k["verdict"],
                           "kind": kind(k), "detail": detail(k), "in_scope": k["instruction"] in scope,
                           "policy": k.get("policy", "")} if k else None),
            "killed_by_record": k,
            "tiers_run": sorted({r["tier"] for r in rs}, key=TIERS.index),
            "runs": len(rs),
            "out_of_scope_kills": len(out_scope),
            "in_scope_kills": len(in_scope),
        })
    return out


def stage_own(mutants: list, pools: dict, jobs: int) -> None:
    """Complete the per-instruction view.  The campaign stops a mutant at its first in-scope kill, so for a
    shared mutant the other instructions in its scope never got to try their own cases in the later tiers.
    For every (mutant, instruction) pair without an own kill this stage runs that instruction's cases in the
    tiers after the stop tier: a P1 sample (T1 / T2) and a stress sample (T3)."""
    probes = load_probes()
    baseline = {r["id"]: r["verdict"] for r in load_jsonl(OUT / "baseline.jsonl")}
    valid = {i for i, v in baseline.items() if v == "PASS"} | set(probes)
    campaign = load_jsonl(OUT / "campaign.jsonl")
    report = summarize(mutants, campaign, probes)
    done = {(r["mutant"], r["tier"], r["id"]) for r in campaign}
    todo, pairs = [], 0
    for m in report:
        stop = max((TIERS.index(t) for t in m["tiers_run"]), default=-1)      # last tier the mutant reached
        for i in m["scope"]:
            if i in m["killed_by_own"]:
                continue
            pairs += 1
            p1 = select(pools["P1_by"].get(i, []), 96)
            stress = select([c for c in pools["P3_by"].get(i, []) if c["klass"] != "F"], 48)
            plan = [("T1", p1[:32]), ("T2", p1[32:96]), ("T3", stress)]
            for tier, cases in plan:
                if TIERS.index(tier) <= stop:
                    continue                                   # that tier already ran for every in-scope instruction
                for c in cases:
                    if c["id"] in valid and (m["id"], tier, c["id"]) not in done:
                        todo.append(dict(c, mutant=m["id"], tier=tier))
    print(f"own: {pairs} (mutant, instruction) pairs without an own kill, {len(todo)} runs")
    if todo:
        run_many(todo, OUT / "campaign.jsonl", jobs)
    report = summarize(mutants, load_jsonl(OUT / "campaign.jsonl"), probes)
    own = sum(len(r["killed_by_own"]) for r in report)
    total = sum(len(r["scope"]) for r in report)
    print(f"own: {own} of {total} (mutant, instruction) pairs now have an own kill")


def stage_sweep(mutants: list, pools: dict, jobs: int) -> None:
    """Make 'survived' exact: the tiers sample the pools for mutants that touch several instructions
    (a budget per tier), so a decisive case can be missed.  For every mutant that is still alive this
    stage runs *all* valid cases of every instruction in its scope (P1 as T2, stress as T3)."""
    probes = load_probes()
    baseline = {r["id"]: r["verdict"] for r in load_jsonl(OUT / "baseline.jsonl")}
    valid = {i for i, v in baseline.items() if v == "PASS"} | set(probes)
    campaign = load_jsonl(OUT / "campaign.jsonl")
    done = {(r["mutant"], r["tier"], r["id"]) for r in campaign}
    todo = []
    alive = [m for m in summarize(mutants, campaign, probes) if m["status"] in ("survived", "killed-out-of-scope-only")]
    for m in alive:
        for insn in m["scope"]:
            stress = pools["P3_by"].get(insn, [])
            for tier, cases in (("T2", pools["P1_by"].get(insn, [])),
                                ("T3", [c for c in stress if c["klass"] != "F"])):
                for c in cases:
                    if c["id"] in valid and (m["id"], tier, c["id"]) not in done:
                        todo.append(dict(c, mutant=m["id"], tier=tier))
    print(f"sweep: {len(alive)} mutants still alive, {len(todo)} runs to try every case of their scope")
    if todo:
        run_many(todo, OUT / "campaign.jsonl", jobs)
    report = summarize(mutants, load_jsonl(OUT / "campaign.jsonl"), probes)
    print("sweep result:", "  ".join(f"{s}={sum(1 for r in report if r['status'] == s)}"
                                     for s in ("killed", "killed-out-of-scope-only", "survived")))


def stage_report(mutants: list) -> None:
    campaign = load_jsonl(OUT / "campaign.jsonl")
    report = summarize(mutants, campaign, load_probes())
    for r in report:
        r.pop("killed_by_record", None)
    (OUT / "mutants.json").write_text(json.dumps({"mutants": report}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    with (OUT / "summary.tsv").open("w", encoding="utf-8") as s:
        s.write("id\toperator\tfault_class\tstatus\tkilled_at\tobserved\tkiller\tverdict\tkilling_instruction\tdetail\tscope\twhat\n")
        for r in report:
            k = r["killed_by"] or {}
            s.write("\t".join(str(x) for x in (
                r["id"], r["operator"], r["fault_class"], r["status"], k.get("tier", "-"), k.get("kind", "-"),
                k.get("id", "-"), k.get("verdict", "-"), k.get("instruction", "-"), k.get("detail", "-").replace("\t", " "),
                ",".join(r["scope"]), r["what"])) + "\n")
    # per-instruction table: a mutant counts as killed *for instruction i* only when one of i's OWN cases
    # fails.  The campaign stops a mutant at its first in-scope kill, so for a shared mutant the own-kill
    # of the other instructions in its scope is known only up to that tier (lower bound; stage "own" completes it).
    insns = sorted({i for m in mutants for i in m["scope"]})
    rows = {}
    for i in insns:
        row = defaultdict(int)
        for r in report:
            if i not in r["scope"]:
                continue
            row["mutants"] += 1
            t = r["killed_by_own"].get(i)
            if t:
                row["own_" + t] += 1
            elif r["status"] == "killed":
                row["other"] += 1
            else:
                row["survived"] += 1
        rows[i] = row
    with (OUT / "by-instruction.tsv").open("w", encoding="utf-8") as s:
        s.write("instruction\tmutants_in_scope\t" + "\t".join(f"own_kill_{t}" for t in TIERS)
                + "\tnot_killed_by_own_tests_up_to_the_stop_tier\tsurvived\tscore\n")
        for i in insns:
            row = rows[i]
            total = row["mutants"]
            own = sum(row["own_" + t] for t in TIERS)
            s.write(f"{i}\t{total}\t" + "\t".join(str(row["own_" + t]) for t in TIERS)
                    + f"\t{row['other']}\t{row['survived']}\t{own / total if total else 0:.3f}\n")
    counts = defaultdict(lambda: defaultdict(int))
    for r in report:
        counts[r["status"]][r["killed_by"]["tier"] if r["killed_by"] else "-"] += 1
    print(f"{'status':28} " + "  ".join(TIERS))
    for status, by_tier in counts.items():
        print(f"{status:28} " + "  ".join(f"{by_tier.get(t, 0):3}" for t in TIERS))
    kinds = defaultdict(lambda: defaultdict(int))
    for r in report:
        if r["killed_by"]:
            kinds[r["killed_by"]["tier"]][r["killed_by"]["kind"]] += 1
    for tier in TIERS:
        if kinds[tier]:
            print(f"{tier} observed: " + ", ".join(f"{k}={v}" for k, v in sorted(kinds[tier].items())))
    print("\nsurvivors (no test distinguishes the mutant):")
    for r in report:
        if r["status"] == "survived":
            print(f"  {r['id']:4} {r['status']:15} {r['operator']:22} {r['what']}")
    print(f"\nwritten: {OUT / 'mutants.json'}, summary.tsv, by-instruction.tsv")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--stage", required=True, choices=("baseline", "campaign", "sweep", "own", "witness", "report"))
    parser.add_argument("-j", "--jobs", type=int, default=16)
    parser.add_argument("--mutants", default="", help="comma list of mutant ids (campaign/report)")
    parser.add_argument("--tiers", default="", help="comma list of tiers for the campaign stage (default: all)")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / "mutants" / "manifest.json").read_text(encoding="utf-8"))["mutants"]
    if args.mutants:
        wanted = {int(x) for x in args.mutants.split(",")}
        manifest = [m for m in manifest if m["id"] in wanted]
    manifest.sort(key=lambda m: m["id"])
    pools = load_pools()
    print("pools: " + ", ".join(f"{k}={len(v)}" for k, v in pools.items() if not k.endswith("_by")))
    print(f"build: {base.AME_GEM5}")
    started = time.time()
    {"baseline": lambda: stage_baseline(pools, args.jobs),
     "campaign": lambda: stage_campaign(manifest, pools, args.jobs,
                                        tuple(t for t in TIERS if t in args.tiers.split(",")) if args.tiers else TIERS),
     "own": lambda: stage_own(manifest, pools, args.jobs),
     "sweep": lambda: stage_sweep(manifest, pools, args.jobs),
     "witness": lambda: stage_witness(manifest, args.jobs),
     "report": lambda: stage_report(manifest)}[args.stage]()
    print(f"stage {args.stage} finished in {time.time() - started:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
