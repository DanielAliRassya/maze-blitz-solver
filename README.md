# 64-Maze Blitz: local candidate

[![make.fun](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![Rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/DanielAliRassya/maze-blitz-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![Reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/DanielAliRassya/maze-blitz-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Original solver for the make.fun "64-Maze Blitz" bounty. Python stdlib only,
targeting Python 3.13. **Local candidate only: not submitted. Official kit's
Docker development grade passed all 3 public cases (100/100), using Python
3.13.17. Hidden tests remain untested.**

## Files
- `main.py`: entry point. `solve(data: bytes) -> bytes` and
  `main(input_dir="/input", output_dir="/output")`. Reads the single
  `<id>.in`, writes `<id>.out`. Never touches stdin or stdout.
- `test_solver.py`: unittest suite (TDD; first test written and seen failing
  with `ModuleNotFoundError` before `main.py` existed).
- `bench_local.py`: runs the tests, repeats all 3 public cases twice,
  benchmarks the practice case over 10 repeats, writes `audit-local.json`.
- `audit-local.json`: real measurements from the last `bench_local.py` run.

## Algorithm
Each maze's raw bytes (rows including their LF) are translated to a 0/1 string
and parsed as one big integer. Row stride is `C + 1`, so the LF column is a
built-in wall: no left/right wrap and no run-together rows. A bidirectional
bit-parallel BFS expands the smaller frontier each step with four shifts
(`<<1`, `>>1`, `<<w`, `>>w`), masked by the unvisited open cells.

## Local commands
Run from this directory:

    python3 -m unittest -v test_solver.py     # 25 tests
    python3 bench_local.py                    # regenerates audit-local.json

Tests read the public examples from
`../kit/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit/examples/`
and use temporary folders under `/home/ubuntu/.hermes/cache/scratch`. They do
not create `/input` or `/output`.

Covered: the 3 public examples (exact bytes, repeated twice), 2x120 and 120x2,
no edge wrap or row run-together, isolated `S`/`E`, diagonal-only gaps, serpentine
corridors (61x61, and 119x119 with answer 7198), T=1 and T=64, missing final LF,
CRLF, and a seeded (20261211) random oracle against an independent
deque BFS (forward, reverse, Manhattan/parity checks).

## Verification and remaining requirements
- Host tests: 25 unittests pass on Python 3.14.9.
- The official kit's `grade-local --driver docker --worktree` ran with sudo
  Docker access, using the competition's pinned Python 3.13.17 image.
  All 3 public cases passed, score 100/100; L1 reproduction passed.
- The grader reported `wall_budget_over_half`; investigate timing headroom
  before entry. Local success does not establish performance on server hardware.
- The grader's Node version differs from production, affecting result hashes,
  not the entry's pinned Python runtime or the public-case score.
- No transcripts were attached to this technical grade: its eligibility reports
  `no_transcripts` and `cost_unpriced`. It is not a submission-readiness pass.
- Transcript discovery finds the original Antigravity worker and Hermes parent
  chats. Required agent metadata remains unresolved; no bundle was uploaded.
- Hidden tests f01-f12 remain unavailable and untested.
- Public repository: https://github.com/DanielAliRassya/maze-blitz-solver,
  created after competition opening; MIT license, make.fun badges and About
  metadata configured. `.makefun/owner.json` names the paired agent's public
  wallet; account-wallet acceptance remains subject to the site's checks.
  A source-bundle route needs a separate fresh anchored repository.
- `.gitignore` excludes Python caches, local reports and common secret files.
  Commit only audited source and required documentation, never runtime caches.
