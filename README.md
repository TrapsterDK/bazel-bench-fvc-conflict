# bazel-bench-fvc-conflict

Benchmarks two independent changes to Bazel on GitHub-hosted runners, each
against the bazelbuild/bazel master commit it is based on:

- `fvc`: FilesystemValueChecker reuses one thread pool across commands and
  hands keys to its workers in chunks.
- `conflict`: the action conflict check remembers up to 16 top-level target
  sets found free of conflicts.

All three binaries are built from [TrapsterDK/bazel](https://github.com/TrapsterDK/bazel)
at the SHAs in `.github/workflows/bench.yml`.

## Workloads (`bench/gen.py`)

- `files`: 100 packages of 500 source files, each package one genrule over its
  files. Per round and binary: a fresh server, one build, one null build, then
  the measured null build. Metric: the `handleDiffs` profile span.
- `actions`: `//a/...` and `//b/...`, each 2,000 targets of 50 file write
  actions. Per round and binary: a fresh server, builds of `//a/...`,
  `//b/...` and `//a/...`, then the measured builds of `//b/...` and
  `//a/...`. Metric: the sum of the `BuildDriverFunction.checkActionConflicts`
  spans.

Each round runs both binaries one after the other on the same runner, and the
binary that goes first alternates between rounds. Round 0 fills the output bases
and isn't reported. `bench/summarize.py` prints the median of each binary and the
median of the per-round differences. The raw results, logs and profiles are
uploaded as artifacts.
