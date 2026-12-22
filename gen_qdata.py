"""Generate Z2 horizontal-mirror cell-bitset table (qdata.py) for N=4..12.

For each N in 4..12:
  - No N-Queens solution is horizontally self-symmetric for N >= 2, so all
    solutions split cleanly into H_N and mirror(H_N) where H_N = {x : x < mirror(x)}.
  - Each cell (r, c) stores an |H_N|-bit integer bitset S_N(r, c) whose i-th bit
    is 1 iff representative x_i in H_N has a queen at (r, c).
  - Encoded in fixed-width Base32 (alphabet 0-9a-v), wrapped to <= 73 chars/line,
    using strict LF ('\\n') line endings for deterministic byte offsets.
"""

import os

_ALPHA = "0123456789abcdefghijklmnopqrstuv"
_TOTAL = (0, 1, 0, 0, 2, 10, 4, 40, 92, 352, 724, 2680, 14200)
# Per-cell Base32 digit count ceil((TOTAL[n] / 2) / 5) and wrap width (exact divisor <= 76)
_WRAP = {
    4: (1, 1),      # 1 bit  -> 1 digit,  1 line  of 1
    5: (1, 1),      # 5 bits -> 1 digit,  1 line  of 1
    6: (1, 1),      # 2 bits -> 1 digit,  1 line  of 1
    7: (4, 4),      # 20 bits -> 4 digits, 1 line of 4
    8: (10, 10),    # 46 bits -> 10 digits, 1 line of 10
    9: (36, 36),    # 176 bits -> 36 digits, 1 line of 36
    10: (73, 73),   # 362 bits -> 73 digits, 1 line of 73
    11: (268, 67),  # 1340 bits -> 268 digits, 4 lines of 67
    12: (1420, 71), # 7100 bits -> 1420 digits, 20 lines of 71
}
HEADER = b'DATA = """\n'
FOOTER = b'"""\n'


def _to_base32_fixed(val: int, width: int) -> str:
    chars = ["0"] * width
    pos = width - 1
    while val:
        chars[pos] = _ALPHA[val & 31]
        val >>= 5
        pos -= 1
    return "".join(chars)


def _solve_half_representatives(n: int) -> list[tuple[int, ...]]:
    """Enumerate all canonical representatives x < mirror(x) for N-Queens."""
    full = (1 << n) - 1
    n1 = n - 1
    sol = [0] * n
    reps: list[tuple[int, ...]] = []

    def dfs(r: int, cols: int, d1: int, d2: int) -> None:
        if r == n:
            t = tuple(sol)
            mt = tuple(n1 - c for c in t)
            if t < mt:
                reps.append(t)
            return
        av = full ^ (cols | d1 | d2)
        while av:
            b = av & -av
            av ^= b
            sol[r] = b.bit_length() - 1
            dfs(r + 1, cols | b, (d1 | b) >> 1, ((d2 | b) << 1) & full)

    # First row c < n - 1 - c guarantees x < mirror(x); middle col (odd n) checks tuple order
    half = (n + 1) >> 1
    for c in range(half):
        b = 1 << c
        sol[0] = c
        dfs(1, b, b >> 1, (b << 1) & full)
    return reps


def build_qdata(out_path: str) -> dict:
    chunks: list[bytes] = [HEADER]
    offset = len(HEADER)
    bases = [0] * 13
    strides = [0] * 13
    lines_by_n = {}

    for n in range(4, 13):
        reps = _solve_half_representatives(n)
        expected_half = _TOTAL[n] >> 1
        assert len(reps) == expected_half, f"N={n}: got {len(reps)} reps, expected {expected_half}"

        # Verify mirror involution has zero overlap with reps
        n1 = n - 1
        rep_set = set(reps)
        assert len(rep_set) == expected_half
        for t in reps:
            mt = tuple(n1 - c for c in t)
            assert mt not in rep_set, f"N={n}: mirror collision on {t}"

        # Build per-cell bitsets
        cell_bits = [0] * (n * n)
        for idx, t in enumerate(reps):
            bit = 1 << idx
            for r, c in enumerate(t):
                cell_bits[r * n + c] |= bit

        digits, line_w = _WRAP[n]
        assert digits % line_w == 0 and line_w <= 76
        lines_per_cell = digits // line_w
        stride = digits + lines_per_cell

        bases[n] = offset
        strides[n] = stride
        lines_by_n[n] = n * n * lines_per_cell

        for val in cell_bits:
            s = _to_base32_fixed(val, digits)
            for p in range(0, digits, line_w):
                chunks.append((s[p : p + line_w] + "\n").encode("ascii"))

        offset += n * n * stride

    chunks.append(FOOTER)
    blob = b"".join(chunks)

    assert b"\r" not in blob, "CR byte detected in generated data!"
    assert len(blob) == offset + len(FOOTER)

    with open(out_path, "wb") as f:
        f.write(blob)

    # Verify max line length and line count
    raw_lines = blob.split(b"\n")
    max_line = max(len(ln) for ln in raw_lines)
    assert max_line <= 76, f"Line length {max_line} exceeds 76"

    return {
        "bases": tuple(bases),
        "strides": tuple(strides),
        "expected_size": len(blob),
        "total_lines": blob.count(b"\n"),
        "max_line_len": max_line,
        "lines_by_n": lines_by_n,
    }


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "qdata.py")
    info = build_qdata(out)
    print(f"Generated: {out}")
    print(f"EXPECTED_SIZE = {info['expected_size']} bytes")
    print(f"TOTAL_LINES   = {info['total_lines']} lines (max line len = {info['max_line_len']})")
    print(f"_BASE         = {info['bases']}")
    print(f"_STRIDE       = {info['strides']}")
    print(f"Lines by N    = {info['lines_by_n']}")
