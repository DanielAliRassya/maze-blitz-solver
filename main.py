"""64-Maze Blitz solver: bidirectional bit-parallel BFS on big integers.

Each maze's raw rows (each ending in LF) are used as one flat bit-string with
row stride w = C + 1.  The LF column is a built-in wall, so no step can wrap
across a row edge or run rows together.  Python 3.13 stdlib only.
"""
import os

# '.', 'S', 'E' -> open ('1'); everything else ('#', LF) -> wall ('0').
_TRANS = bytes(49 if b in (46, 83, 69) else 48 for b in range(256))


def solve(data):
    if b"\r" in data:
        data = data.replace(b"\r", b"")
    nl = data.index(b"\n")
    t = int(data[:nl])
    pos = nl + 1
    n = len(data)
    out = []
    append = out.append
    translate = _TRANS
    for _ in range(t):
        nl = data.index(b"\n", pos)
        r, c = data[pos:nl].split()
        r = int(r)
        w = int(c) + 1
        pos = nl + 1
        span = r * w
        end = pos + span
        grid = data[pos:end]
        if len(grid) < span:  # final row without trailing LF
            grid += b"\n"
        pos = end
        s_idx = grid.index(83)
        e_idx = grid.index(69)
        if s_idx == e_idx:
            append("0")
            continue
        rem = int(grid.translate(translate), 2)
        fs = 1 << (span - 1 - s_idx)
        fe = 1 << (span - 1 - e_idx)
        rem ^= fs ^ fe
        steps = 0
        ans = -1
        while fs and fe:
            if fs.bit_count() > fe.bit_count():
                fs, fe = fe, fs
            steps += 1
            nxt = (fs << 1) | (fs >> 1) | (fs << w) | (fs >> w)
            if nxt & fe:
                ans = steps
                break
            fs = nxt & rem
            rem ^= fs
        append(str(ans))
    return ("\n".join(out) + "\n").encode("ascii")


def main(input_dir="/input", output_dir="/output"):
    in_files = [f for f in os.listdir(input_dir) if f.endswith(".in")]
    if len(in_files) != 1:
        raise ValueError("expected exactly one .in file, found %d" % len(in_files))
    name = in_files[0]
    with open(os.path.join(input_dir, name), "rb") as f:
        data = f.read()
    result = solve(data)
    out_path = os.path.join(output_dir, name[:-3] + ".out")
    with open(out_path, "wb") as f:
        f.write(result)
    return out_path


if __name__ == "__main__":
    main()
