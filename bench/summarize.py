"""Summarizes results.tsv files written by bench.sh as Markdown.

Usage: summarize.py RESULTS_TSV...

For every measured step: the median of each binary and the median of the
per-round differences (patched - base, the two servers of one round on one
runner). Round 0 only fills the output bases and is left out.
"""

import csv
import statistics
import sys
from collections import defaultdict

MEASURED = {"null", "a", "b"}
METRIC = {"files": "handleDiffs (ms)", "actions": "checkActionConflicts, summed (ms)"}


def main(paths):
    rows = []
    for p in paths:
        with open(p, newline="", encoding="utf-8") as f:
            rows += [r for r in csv.DictReader(f, delimiter="\t") if r["round"] != "0"]
    failed = [r for r in rows if r["rc"] != "0"]
    pairs = defaultdict(dict)
    for r in rows:
        if r["rc"] == "0" and r["step"] in MEASURED:
            pairs[(r["mode"], r["step"])].setdefault(r["round"], {})[r["arm"]] = r
    out = [
        "| workload | step | metric | pairs | base median | patched median | median of patched - base |",
        "|---|---|---|---|---|---|---|",
    ]
    for (mode, step), rounds in sorted(pairs.items()):
        ps = [p for p in rounds.values() if len(p) == 2]
        if not ps:
            continue
        arm = next(a for a in ps[0] if a != "base")
        for key, label in (("metric_ms", METRIC[mode]), ("wall_ms", "command wall time (ms)")):
            base = [float(p["base"][key]) for p in ps]
            new = [float(p[arm][key]) for p in ps]
            diff = statistics.median(n - b for b, n in zip(base, new))
            out.append(
                f"| {mode} | {step} | {label} | {len(ps)} | {statistics.median(base):.0f} "
                f"| {statistics.median(new):.0f} | {diff:+.0f} |"
            )
    if failed:
        out.append("")
        out.append(
            "Failed builds (left out): "
            + ", ".join(f"{r['mode']}/{r['round']}/{r['step']}/{r['arm']} rc={r['rc']}" for r in failed)
        )
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1:])
