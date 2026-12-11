import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
KIT = os.path.join(
    HERE, "..", "kit",
    "u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit",
)
SCRATCH = "/home/ubuntu/.hermes/cache/scratch"
PUBLIC_IDS = ("ex1-brief", "ex2-edges", "p1-practice")

import main as solver_main  # noqa: E402
from main import solve  # noqa: E402


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def public_in(case_id):
    return _read(os.path.join(KIT, "examples", "input", case_id + ".in"))


def public_ref(case_id):
    return _read(os.path.join(KIT, "examples", "reference", case_id + ".out"))


def make_input(mazes):
    """mazes: list of list-of-row-strings -> exact official input bytes."""
    parts = [str(len(mazes))]
    for rows in mazes:
        parts.append("%d %d" % (len(rows), len(rows[0])))
        parts.extend(rows)
    return ("\n".join(parts) + "\n").encode("ascii")


def answers(data):
    return [int(x) for x in data.decode("ascii").split("\n") if x != ""]


# ---------------------------------------------------------------- oracle
def oracle_bfs(rows, src_ch, dst_ch):
    """Plain (row, col) tuple BFS with deque; independent of main.py."""
    R, C = len(rows), len(rows[0])
    for r in range(R):
        for c in range(C):
            if rows[r][c] == src_ch:
                src = (r, c)
            elif rows[r][c] == dst_ch:
                dst = (r, c)
    dist = {src: 0}
    dq = deque([src])
    while dq:
        r, c = dq.popleft()
        if (r, c) == dst:
            return dist[dst]
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < R and 0 <= nc < C and rows[nr][nc] != "#" \
                    and (nr, nc) not in dist:
                dist[(nr, nc)] = dist[(r, c)] + 1
                dq.append((nr, nc))
    return -1


def oracle(rows):
    fwd = oracle_bfs(rows, "S", "E")
    rev = oracle_bfs(rows, "E", "S")
    assert fwd == rev, "oracle self-check failed"
    if fwd != -1:
        (sr, sc), (er, ec) = locate(rows, "S"), locate(rows, "E")
        man = abs(sr - er) + abs(sc - ec)
        assert fwd >= man and (fwd - man) % 2 == 0, "manhattan/parity check"
    return fwd


def locate(rows, ch):
    for r, row in enumerate(rows):
        c = row.find(ch)
        if c != -1:
            return r, c
    raise AssertionError


def random_maze(rng, R, C, density):
    cells = [["#" if rng.random() < density else "." for _ in range(C)]
             for _ in range(R)]
    s, e = rng.sample(range(R * C), 2)
    cells[s // C][s % C] = "S"
    cells[e // C][e % C] = "E"
    return ["".join(row) for row in cells]


def serpentine(n):
    """n x n (n odd) snake; S top-left, E bottom-left or right per parity."""
    rows = []
    for r in range(n):
        if r % 2 == 0:
            rows.append(["."] * n)
        else:
            row = ["#"] * n
            k = (r - 1) // 2
            row[n - 1 if k % 2 == 0 else 0] = "."
            rows.append(row)
    rows[0][0] = "S"
    last_open = n - 1
    # open rows 0,2,..,n-1: enters last row at col n-1 when (n-1)/2-1 is even
    k_last = (n - 1) // 2 - 1
    rows[last_open][0 if k_last % 2 == 0 else n - 1] = "E"
    return ["".join(r) for r in rows]


# ---------------------------------------------------------------- tests
class TestPublicExampleBrief(unittest.TestCase):
    def test_ex1_brief(self):
        self.assertEqual(solve(public_in("ex1-brief")), b"8\n-1\n")


class TestPublicExamples(unittest.TestCase):
    def test_all_three_exact_and_deterministic(self):
        self.assertEqual(len(PUBLIC_IDS), 3)
        for cid in PUBLIC_IDS:
            with self.subTest(case=cid):
                data = public_in(cid)
                first = solve(data)
                second = solve(data)
                self.assertEqual(first, public_ref(cid))
                self.assertEqual(first, second)


class TestEdgeCases(unittest.TestCase):
    def check(self, mazes, expected):
        data = make_input(mazes)
        self.assertEqual(answers(solve(data)), expected)
        self.assertEqual([oracle(m) for m in mazes], expected)

    def test_2x120_corridor(self):
        top = "S" + "." * 118 + "E"
        self.check([[top, "#" * 120]], [119])

    def test_2x120_both_rows_open(self):
        self.check([["S" + "." * 119, "." * 119 + "E"]], [120])

    def test_2x120_blocked(self):
        top = "S" + "." * 58 + "#" + "." * 59 + "E"
        bot = "." * 59 + "#" + "." * 60
        self.check([[top, bot]], [-1])

    def test_120x2_corridor(self):
        rows = ["S#"] + [".#"] * 118 + ["E#"]
        self.check([rows], [119])

    def test_120x2_both_columns_open(self):
        rows = ["S."] + [".."] * 118 + [".E"]
        self.check([rows], [120])

    def test_120x2_blocked(self):
        rows = ["S."] + [".."] * 58 + ["##"] + [".."] * 59 + [".E"]
        self.assertEqual(len(rows), 120)
        self.check([rows], [-1])

    def test_no_left_right_wrap(self):
        self.check([["S###E", "#####"]], [-1])

    def test_no_top_bottom_wrap(self):
        self.check([["#S#", "###", "###", "#E#"]], [-1])

    def test_no_row_concatenation(self):
        # (0,3) and (1,0) are neighbours only if rows were run together.
        self.check([["###S", "E###", "####"]], [-1])
        self.check([["S...", "...E"], ["..S", "E.."]], [4, 3])

    def test_diagonal_only(self):
        self.check([["S#", "#E"]], [-1])

    def test_isolated_e_small(self):
        self.check([["S..", ".#.", ".#E"]], [4])  # control: reachable
        self.check([["S.#", "..#", "##E"]], [-1])  # E boxed in

    def test_isolated_s_and_e_large_room(self):
        n = 80
        base = [["."] * n for _ in range(n)]
        # E walled into a pocket
        e = [row[:] for row in base]
        e[0][0] = "S"
        e[40][40] = "E"
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            e[40 + dr][40 + dc] = "#"
        # S walled into a pocket
        s = [row[:] for row in base]
        s[40][40] = "S"
        s[n - 1][n - 1] = "E"
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            s[40 + dr][40 + dc] = "#"
        mazes = [["".join(r) for r in e], ["".join(r) for r in s]]
        self.check(mazes, [-1, -1])

    def test_long_serpentine_61(self):
        rows = serpentine(61)
        expected = oracle(rows)
        self.assertGreater(expected, 1000)
        self.check([rows], [expected])

    def test_long_serpentine_119_known_length(self):
        rows = serpentine(119)
        self.assertEqual(oracle(rows), 61 * 118)
        self.check([rows], [61 * 118])

    def test_single_max_maze_t1(self):
        rng = random.Random(1)
        m = random_maze(rng, 120, 120, 0.3)
        self.check([m], [oracle(m)])

    def test_t64_batch(self):
        rng = random.Random(64)
        mazes = [random_maze(rng, rng.randint(2, 30), rng.randint(2, 30),
                             rng.random() * 0.6) for _ in range(64)]
        self.check(mazes, [oracle(m) for m in mazes])

    def test_missing_final_lf(self):
        data = public_in("ex1-brief").rstrip(b"\n")
        self.assertEqual(solve(data), b"8\n-1\n")

    def test_crlf_input(self):
        data = public_in("ex1-brief").replace(b"\n", b"\r\n")
        self.assertEqual(solve(data), b"8\n-1\n")

    def test_adjacent_s_e(self):
        self.check([["SE", "##"], ["S#", "E#"]], [1, 1])


class TestSeededOracle(unittest.TestCase):
    def test_random_batches(self):
        rng = random.Random(20261211)
        total = 0
        for batch in range(60):
            t = rng.randint(1, 64) if batch % 3 == 0 else rng.randint(1, 8)
            mazes = []
            for _ in range(t):
                kind = rng.random()
                if kind < 0.2:      # skinny
                    R, C = (2, rng.randint(2, 60)) if rng.random() < .5 \
                        else (rng.randint(2, 60), 2)
                elif kind < 0.4:    # small
                    R, C = rng.randint(2, 6), rng.randint(2, 6)
                else:
                    R, C = rng.randint(2, 60), rng.randint(2, 60)
                density = rng.choice([0.0, 0.05, 0.2, 0.35, 0.45, 0.55, 0.65])
                mazes.append(random_maze(rng, R, C, density))
            got = answers(solve(make_input(mazes)))
            want = [oracle(m) for m in mazes]
            self.assertEqual(got, want, "batch %d" % batch)
            total += t
        self.assertGreaterEqual(total, 300)


class TestFileIO(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(dir=SCRATCH, prefix="mazetest-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.in_dir = os.path.join(self.root, "in")
        self.out_dir = os.path.join(self.root, "out")
        os.mkdir(self.in_dir)
        os.mkdir(self.out_dir)

    def put(self, cid):
        with open(os.path.join(self.in_dir, cid + ".in"), "wb") as f:
            f.write(public_in(cid))

    def test_main_writes_expected_out(self):
        for cid in ("ex1-brief", "ex2-edges"):
            for f in os.listdir(self.in_dir):
                os.remove(os.path.join(self.in_dir, f))
            self.put(cid)
            path = solver_main.main(self.in_dir, self.out_dir)
            self.assertEqual(path, os.path.join(self.out_dir, cid + ".out"))
            self.assertEqual(_read(path), public_ref(cid))

    def test_main_requires_exactly_one_input(self):
        with self.assertRaises(ValueError):
            solver_main.main(self.in_dir, self.out_dir)
        self.put("ex1-brief")
        self.put("ex2-edges")
        with self.assertRaises(ValueError):
            solver_main.main(self.in_dir, self.out_dir)

    def test_subprocess_closed_stdin_no_official_dirs(self):
        before = (os.path.exists("/input"), os.path.exists("/output"))
        self.put("p1-practice")
        code = ("import sys; sys.path.insert(0, %r); import main; "
                "main.main(%r, %r)" % (HERE, self.in_dir, self.out_dir))
        proc = subprocess.run([sys.executable, "-c", code],
                              stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, b"")
        self.assertEqual(_read(os.path.join(self.out_dir, "p1-practice.out")),
                         public_ref("p1-practice"))
        self.assertEqual(before,
                         (os.path.exists("/input"), os.path.exists("/output")))


if __name__ == "__main__":
    unittest.main()
