"""Local audit/benchmark harness (stdlib only). Writes audit-local.json.

Run:  python3 bench_local.py
Everything recorded here is measured by this script on this host; nothing is
copied from an official grader.
"""
import json
import os
import re
import resource
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
KIT = os.path.join(
    HERE, "..", "kit",
    "u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit",
)
SCRATCH = "/home/ubuntu/.hermes/cache/scratch"
IDS = ("ex1-brief", "ex2-edges", "p1-practice")
REPEATS = 10


def rd(path):
    with open(path, "rb") as f:
        return f.read()


def children_cpu():
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    return ru.ru_utime + ru.ru_stime


def run_timed(argv):
    """Run argv with closed stdin; return (wall_s, child_cpu_s, returncode)."""
    c0 = children_cpu()
    t0 = time.perf_counter()
    p = subprocess.run(argv, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    wall = time.perf_counter() - t0
    return wall, children_cpu() - c0, p.returncode


def stats(xs):
    return {"min": min(xs), "median": statistics.median(xs),
            "mean": statistics.fmean(xs), "max": max(xs), "runs": xs}


def entry_cmd(in_dir, out_dir):
    code = ("import sys; sys.path.insert(0, %r); import main; "
            "main.main(%r, %r)" % (HERE, in_dir, out_dir))
    return [sys.executable, "-c", code]


def main():
    audit = {"generated_by": "bench_local.py",
             "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             "disclaimer": "Local measurements only. Not the official grader; "
                           "hidden tests were not run."}

    audit["python"] = {"executable": sys.executable,
                       "version": sys.version.replace("\n", " "),
                       "python3.13_on_path": shutil.which("python3.13")}

    d = subprocess.run(["docker", "info"], capture_output=True, text=True)
    audit["docker_info"] = {"returncode": d.returncode,
                            "stderr_tail": d.stderr.strip().splitlines()[-1:]}

    # unittest run
    t0 = time.perf_counter()
    u = subprocess.run([sys.executable, "-m", "unittest", "test_solver.py"],
                       cwd=HERE, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True)
    m = re.search(r"Ran (\d+) tests? in ([\d.]+)s", u.stderr)
    audit["unittest"] = {"returncode": u.returncode,
                         "tests_run": int(m.group(1)) if m else None,
                         "reported_seconds": float(m.group(2)) if m else None,
                         "last_line": u.stderr.strip().splitlines()[-1],
                         "wall_s": time.perf_counter() - t0}

    root = tempfile.mkdtemp(dir=SCRATCH, prefix="bench-")
    try:
        # public cases, each twice, fresh process + file I/O + closed stdin
        pub = {}
        for cid in IDS:
            expected = rd(os.path.join(KIT, "examples", "reference", cid + ".out"))
            outs = []
            for run in (1, 2):
                in_dir = os.path.join(root, "%s-r%d-in" % (cid, run))
                out_dir = os.path.join(root, "%s-r%d-out" % (cid, run))
                os.mkdir(in_dir)
                os.mkdir(out_dir)
                shutil.copy(os.path.join(KIT, "examples", "input", cid + ".in"),
                            in_dir)
                _, _, rc = run_timed(entry_cmd(in_dir, out_dir))
                got = rd(os.path.join(out_dir, cid + ".out")) if rc == 0 else None
                outs.append(got)
            pub[cid] = {"runs": 2,
                        "exact_match_reference": [o == expected for o in outs],
                        "run1_equals_run2": outs[0] == outs[1]}
        audit["public_cases_twice"] = pub
        audit["public_all_pass"] = all(
            all(v["exact_match_reference"]) and v["run1_equals_run2"]
            for v in pub.values())

        # 10-repeat benchmark on practice case
        in_dir = os.path.join(root, "bench-in")
        out_dir = os.path.join(root, "bench-out")
        os.mkdir(in_dir)
        os.mkdir(out_dir)
        shutil.copy(os.path.join(KIT, "examples", "input", "p1-practice.in"), in_dir)
        data = rd(os.path.join(in_dir, "p1-practice.in"))

        import main as solver
        solver.solve(data)  # warm-up (not recorded)
        iw, ic = [], []
        for _ in range(REPEATS):
            w0, c0 = time.perf_counter(), time.process_time()
            solver.solve(data)
            iw.append(time.perf_counter() - w0)
            ic.append(time.process_time() - c0)

        ew, ec, nw, nc = [], [], [], []
        for _ in range(REPEATS):
            w, c, rc = run_timed(entry_cmd(in_dir, out_dir))
            assert rc == 0
            ew.append(w)
            ec.append(c)
            w, c, rc = run_timed([sys.executable, "-c", ""])
            nw.append(w)
            nc.append(c)
        audit["benchmark_p1_practice"] = {
            "repeats": REPEATS,
            "input_bytes": len(data),
            "in_process_solve_wall_s": stats(iw),
            "in_process_solve_cpu_s": stats(ic),
            "subprocess_entry_wall_s": stats(ew),
            "subprocess_entry_cpu_s": stats(ec),
            "null_python_wall_s": stats(nw),
            "null_python_cpu_s": stats(nc),
            "net_median_wall_s": statistics.median(ew) - statistics.median(nw),
            "net_median_cpu_s": statistics.median(ec) - statistics.median(nc),
            "note": "subprocess entry = python -c wrapper calling main.main() "
                    "with temp dirs; includes interpreter start. Host Python "
                    "is not 3.13; official time cap 0.75 s is NOT verified here.",
        }
    finally:
        shutil.rmtree(root, ignore_errors=True)

    files = {}
    total = 0
    for name in sorted(os.listdir(HERE)):
        p = os.path.join(HERE, name)
        if os.path.isfile(p):
            files[name] = os.path.getsize(p)
            total += files[name]
    audit["sizes_bytes"] = {"files": files, "total": total,
                            "under_1MiB": total < 1024 * 1024}
    audit["not_created"] = {"/input": os.path.exists("/input"),
                            "/output": os.path.exists("/output"),
                            ".git": os.path.exists(os.path.join(HERE, ".git")),
                            "LICENSE": os.path.exists(os.path.join(HERE, "LICENSE"))}

    with open(os.path.join(HERE, "audit-local.json"), "w") as f:
        json.dump(audit, f, indent=2)
        f.write("\n")
    print(json.dumps({k: audit[k] for k in
                      ("unittest", "public_all_pass", "python")}, indent=2))
    b = audit["benchmark_p1_practice"]
    print("in-process solve median wall %.1f ms / cpu %.1f ms" % (
        b["in_process_solve_wall_s"]["median"] * 1e3,
        b["in_process_solve_cpu_s"]["median"] * 1e3))
    print("subprocess entry median wall %.1f ms / cpu %.1f ms; null %.1f / %.1f" % (
        b["subprocess_entry_wall_s"]["median"] * 1e3,
        b["subprocess_entry_cpu_s"]["median"] * 1e3,
        b["null_python_wall_s"]["median"] * 1e3,
        b["null_python_cpu_s"]["median"] * 1e3))


if __name__ == "__main__":
    main()
