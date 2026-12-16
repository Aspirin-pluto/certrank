import json, collections, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "run", "runs.jsonl")
REP = os.path.join(HERE, "run", "runs.jsonl")

solvers = ["cadical195", "mergesat3", "glucose4", "maplesat"]
base_rows = [json.loads(l) for l in open(BASE, encoding="utf-8")]
rep_rows = [json.loads(l) for l in open(REP, encoding="utf-8")]
bb = {(r["instance_id"], r["solver"]): r for r in base_rows}
reps = {1: {}, 2: {}, 3: {}}
for r in rep_rows:
    oid, rep = r["instance_id"].rsplit("__r", 1)
    reps[int(rep)][(oid, r["solver"])] = r
insts = sorted({r["instance_id"].rsplit("__r", 1)[0] for r in rep_rows})
assert len(rep_rows) == 1200 and len(insts) == 100
assert all(len(reps[k]) == 400 for k in reps)


def capped(r, h):
    if r.get("status") == "timeout" or r.get("timed_out"):
        return h
    return min(r["solve_s"], h)


def means(d, h):
    return {s: sum(capped(d[(i, s)], h) for i in insts) / len(insts) for s in solvers}


def gap(d, h):
    m = means(d, h)
    return m["glucose4"] - m["maplesat"]


def crossing(d):
    prev = None
    for k in range(10, 1001):
        h = k / 10.0
        g = gap(d, h)
        if prev is not None and prev[1] < 0 <= g:
            return prev[0], h
        prev = (h, g)
    return None


def status_conflicts():
    bad = 0
    for i in insts:
        for s in solvers:
            sts = {reps[r][(i, s)]["status"] for r in (1, 2, 3)} - {"timeout"}
            if len(sts) > 1:
                bad += 1
    return bad


budgets = [1, 10, 60, 100]
summary = {
    "rows": len(rep_rows),
    "status": dict(collections.Counter(r["status"] for r in rep_rows)),
    "timeouts": sum(1 for r in rep_rows if r.get("timed_out")),
    "errors": sum(1 for r in rep_rows if r["status"] == "error"),
    "logical_status_conflicts_across_repeats": status_conflicts(),
    "budgets": {},
}
for h in budgets:
    entry = {"base": means(bb, h)}
    for k in (1, 2, 3):
        entry["rep%d" % k] = means(reps[k], h)
    entry["gap_base"] = gap(bb, h)
    entry["gap_reps"] = [gap(reps[k], h) for k in (1, 2, 3)]
    summary["budgets"][str(h)] = entry
summary["crossings"] = {"base": crossing(bb), **{"rep%d" % k: crossing(reps[k]) for k in (1, 2, 3)}}

# CaDiCaL seed axis (base default vs seeds 1-3)
summary["cadical_seeds"] = {}
for h in [60, 100]:
    summary["cadical_seeds"][str(h)] = {
        "base_default": means(bb, h)["cadical195"],
        "seed1": means(reps[1], h)["cadical195"],
        "seed2": means(reps[2], h)["cadical195"],
        "seed3": means(reps[3], h)["cadical195"],
    }

with open(os.path.join(HERE, "repeat_results.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

lines = []
lines.append("# 100 秒上限、3 次重复稳健性实验\n")
lines.append("数据：`../run/runs.jsonl`（base，默认）与 `run/runs.jsonl`（3 次重复，100s cap）。")
lines.append("重复设置：每个实例、每个求解器、3 次；CaDiCaL195 使用 seed=1/2/3，MergeSat 3 / Glucose 4 / MapleSAT 无 PySAT seed 接口，只做独立重跑。")
lines.append("面板：本表 base 与重复均按 100 个实例计算（timeout 是有效行；base 的唯一 error 行在 MergeSat3，不进入 Glucose4−MapleSAT 差）。因此 base 的 CaDiCaL/MergeSat 列与正文 Table 11 的 99 个共同有效实例面板略不同，但 G−M 差与正文的 −0.62/+0.34 一致。\n")
lines.append(f"- 完成度：{len(rep_rows)}/1200；状态 {summary['status']}；timeout {summary['timeouts']}；error {summary['errors']}")
lines.append(f"- 重复间 SAT/UNSAT 逻辑冲突：{summary['logical_status_conflicts_across_repeats']}")
lines.append("- 60/100 秒截断均值与 Glucose4−MapleSAT 差：\n")
lines.append("| 预算 h | 运行 | CaDiCaL195 | MergeSat3 | Glucose4 | MapleSAT | G−M |")
lines.append("|---:|---|---:|---:|---:|---:|---:|")
for h in budgets:
    for key, label in [("base", "base 5000s"), ("rep1", "rep1"), ("rep2", "rep2"), ("rep3", "rep3")]:
        m = summary["budgets"][str(h)][key]
        lines.append("| %s | %s | %.3f | %.3f | %.3f | %.3f | %+.4f |" % (
            h, label, m["cadical195"], m["mergesat3"], m["glucose4"], m["maplesat"],
            m["glucose4"] - m["maplesat"]))
lines.append("\n- 60→100 秒 G−M 由负转正的交叉点（0.1 秒网格）：")
for k, v in summary["crossings"].items():
    lines.append(f"  - {k}: {v}")
lines.append("\n- CaDiCaL seed 轴（均值，秒）：")
for h, d in summary["cadical_seeds"].items():
    lines.append(f"  - h={h}: " + ", ".join(f"{k}={v:.3f}" for k, v in d.items()))
open(os.path.join(HERE, "repeat_summary.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

# figure
hs = [1, 1.5, 2, 3, 5, 7, 10, 15, 20, 30, 40, 50, 60, 70, 80, 90, 100]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(hs, [gap(bb, h) for h in hs], "k-", lw=2.0, label="base (5,000 s records)")
for k, c in zip((1, 2, 3), ("#1f77b4", "#ff7f0e", "#2ca02c")):
    ax.plot(hs, [gap(reps[k], h) for h in hs], "--", lw=1.3, color=c, label="repeat %d (100 s cap)" % k)
ax.axhline(0, color="0.4", lw=0.8)
ax.axvline(60, color="0.7", lw=0.7, ls=":")
ax.axvline(100, color="0.7", lw=0.7, ls=":")
ax.set_xscale("log")
ax.set_xlim(1, 100)
ax.set_xlabel("time budget h (s)")
ax.set_ylabel("Glucose 4 - MapleSAT (s)")
ax.legend(fontsize=7, frameon=False)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "fig_repeat_gap.pdf"))
fig.savefig(os.path.join(HERE, "fig_repeat_gap.png"), dpi=200)
print("\n".join(lines[:40]))
