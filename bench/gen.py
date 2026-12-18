"""Writes a synthetic workspace for bench.sh.

Usage: gen.py MODE DIR
  files    100 packages of 500 source files each, all of a package's files the
           inputs of one genrule: a null build checks 50k source files.
  actions  two disjoint target sets, //a/... and //b/..., each 40 packages of
           50 targets that each register 50 file write actions (100k actions
           per set).
"""

import os
import sys


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main(mode, root):
    write(os.path.join(root, "MODULE.bazel"), "")
    write(os.path.join(root, "BUILD.bazel"), "")
    if mode == "files":
        for p in range(100):
            for f in range(500):
                write(os.path.join(root, f"p{p}", f"f{f}.txt"), f"{p} {f}\n")
            write(
                os.path.join(root, f"p{p}", "BUILD.bazel"),
                'genrule(name = "g", srcs = glob(["*.txt"]), outs = ["g.out"], cmd = "echo > $@")\n',
            )
    elif mode == "actions":
        write(
            os.path.join(root, "defs.bzl"),
            """def _impl(ctx):
    outs = []
    for i in range(50):
        out = ctx.actions.declare_file("%s_%d.txt" % (ctx.label.name, i))
        ctx.actions.write(out, "%s %d\\n" % (ctx.label, i))
        outs.append(out)
    return [DefaultInfo(files = depset(outs))]

many = rule(implementation = _impl)
""",
        )
        for s in "ab":
            for p in range(40):
                write(
                    os.path.join(root, s, f"p{p}", "BUILD.bazel"),
                    'load("//:defs.bzl", "many")\n\n'
                    + "".join(f'many(name = "t{t}")\n' for t in range(50)),
                )
    else:
        sys.exit(f"unknown mode {mode}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
