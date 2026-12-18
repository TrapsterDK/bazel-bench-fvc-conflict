"""Prints the summed duration in ms of the profile events with the given names.

Usage: spans.py PROFILE_JSON_GZ NAME...
Prints one tab-separated column per name.
"""

import gzip
import json
import sys


def main(path, names):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        events = json.load(f)["traceEvents"]
    sums = dict.fromkeys(names, 0)
    for e in events:
        if e.get("ph") == "X" and e.get("name") in sums:
            sums[e["name"]] += e.get("dur", 0)
    print("\t".join(f"{sums[n] / 1000:.1f}" for n in names))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
