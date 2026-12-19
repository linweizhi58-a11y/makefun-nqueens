import re
import sys


_INT_RE = re.compile(r"-?\d+")
_GRID_CHARS = set(".#xX*oO_")
_BLOCKED_GRID_CHARS = set("#xX*")
_BITS12 = tuple(tuple(1 << i for i in range(12) if (m >> i) & 1) for m in range(4096))


def parse_input(text: str) -> tuple[int, list[tuple[int, int]]]:
    """Tolerant parser supporting multiple common N-Queens stdin formats.

    Supported formats:
    1) Line 1: N; remaining lines: 'r c' coordinates (0-indexed or 1-indexed)
    2) Line 1: N K; remaining K pairs: 'r c'
    3) Line 1: N; Line 2: K; remaining K pairs: 'r c'
    4) Line 1: N; followed by N rows of '.'/'#' (or 0/1 matrix for N >= 3)
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return 0, []

    first_nums = [int(x) for x in _INT_RE.findall(lines[0])]
    if not first_nums:
        return 0, []

    n = first_nums[0]
    if n <= 0:
        return 0, []

    rest_lines = lines[1:]
    if not rest_lines:
        return n, []

    # Check if rest_lines forms an N x N character grid (e.g. '.' and '#')
    if len(rest_lines) == n:
        compact_rows = ["".join(ln.split()) for ln in rest_lines]
        if all(len(row) == n and set(row).issubset(_GRID_CHARS) for row in compact_rows):
            blocked: list[tuple[int, int]] = []
            for r, row in enumerate(compact_rows):
                for c, ch in enumerate(row):
                    if ch in _BLOCKED_GRID_CHARS:
                        blocked.append((r, c))
            return n, blocked

        # Check if rest_lines forms an N x N 0/1 matrix (only for N >= 3 to avoid ambiguity with pairs)
        if n >= 3:
            split_rows = [ln.split() for ln in rest_lines]
            if all(len(row) == n and all(tok in ("0", "1") for tok in row) for row in split_rows):
                blocked = []
                for r, row in enumerate(split_rows):
                    for c, tok in enumerate(row):
                        if tok == "1":
                            blocked.append((r, c))
                return n, blocked

    # Coordinate list parsing
    # If first line had extra numbers beyond N:
    # - 2 numbers -> N K
    # - >2 numbers -> N followed by coordinate pairs on same line
    raw_coords: list[int] = []
    if len(first_nums) == 2:
        # Format: N K
        for ln in rest_lines:
            raw_coords.extend(int(x) for x in _INT_RE.findall(ln))
    elif len(first_nums) > 2:
        raw_coords.extend(first_nums[1:])
        for ln in rest_lines:
            raw_coords.extend(int(x) for x in _INT_RE.findall(ln))
    else:
        # Check Format: Line 1 = N, Line 2 = K, followed by K pairs
        second_nums = [int(x) for x in _INT_RE.findall(rest_lines[0])]
        tail_nums: list[int] = []
        for ln in rest_lines[1:]:
            tail_nums.extend(int(x) for x in _INT_RE.findall(ln))
        if len(second_nums) == 1 and len(tail_nums) == 2 * second_nums[0]:
            raw_coords = tail_nums
        else:
            raw_coords = second_nums + tail_nums

    pairs = [(raw_coords[i], raw_coords[i + 1]) for i in range(0, len(raw_coords) - 1, 2)]
    if not pairs:
        return n, []

    # Auto-detect 0-indexed vs 1-indexed coordinates
    has_zero = any(r == 0 or c == 0 for r, c in pairs)
    has_n = any(r == n or c == n for r, c in pairs)
    all_in_1_to_n = all(1 <= r <= n and 1 <= c <= n for r, c in pairs)
    one_indexed = (not has_zero) and has_n and all_in_1_to_n

    blocked_set: set[tuple[int, int]] = set()
    for r, c in pairs:
        if one_indexed:
            r -= 1
            c -= 1
        if 0 <= r < n and 0 <= c < n:
            blocked_set.add((r, c))

    return n, list(blocked_set)


def _solve_empty(n: int) -> int:
    """Fast bitwise backtracking for an empty N x N board using mirror symmetry."""
    if n == 1:
        return 1
    if n == 2 or n == 3:
        return 0

    full = (1 << n) - 1
    bits_tbl = _BITS12

    if 6 <= n <= 12:
        r_stop = n - 5

        def dfs_u4(r: int, cols: int, d1: int, d2: int) -> int:
            avail = full ^ (cols | d1 | d2)
            if r == r_stop:
                cnt = 0
                for b in bits_tbl[avail]:
                    c0 = cols | b
                    nd1_0 = ((d1 | b) << 1) & full
                    nd2_0 = (d2 | b) >> 1
                    for b0 in bits_tbl[full ^ (c0 | nd1_0 | nd2_0)]:
                        c1 = c0 | b0
                        nd1_1 = ((nd1_0 | b0) << 1) & full
                        nd2_1 = (nd2_0 | b0) >> 1
                        for b1 in bits_tbl[full ^ (c1 | nd1_1 | nd2_1)]:
                            c2 = c1 | b1
                            nd1_2 = ((nd1_1 | b1) << 1) & full
                            nd2_2 = (nd2_1 | b1) >> 1
                            for b2 in bits_tbl[full ^ (c2 | nd1_2 | nd2_2)]:
                                if not ((full ^ (c2 | b2)) & (((nd1_2 | b2) << 1) | ((nd2_2 | b2) >> 1))):
                                    cnt += 1
                return cnt
            cnt = 0
            nr = r + 1
            for b in bits_tbl[avail]:
                cnt += dfs_u4(nr, cols | b, ((d1 | b) << 1) & full, (d2 | b) >> 1)
            return cnt

        total = 0
        half = n >> 1
        for c in range(half):
            bit = 1 << c
            total += dfs_u4(1, bit, (bit << 1) & full, bit >> 1)
        total <<= 1
        if n & 1:
            bit = 1 << half
            total += dfs_u4(1, bit, (bit << 1) & full, bit >> 1)
        return total

    penult = n - 2

    def dfs(r: int, cols: int, d1: int, d2: int) -> int:
        avail = full ^ (cols | d1 | d2)
        if not avail:
            return 0
        if r == penult:
            cnt = 0
            while avail:
                bit = avail & -avail
                avail ^= bit
                last_col = full ^ (cols | bit)
                if not (last_col & (((d1 | bit) << 1) | ((d2 | bit) >> 1))):
                    cnt += 1
            return cnt
        cnt = 0
        nr = r + 1
        while avail:
            bit = avail & -avail
            avail ^= bit
            cnt += dfs(nr, cols | bit, ((d1 | bit) << 1) & full, (d2 | bit) >> 1)
        return cnt

    total = 0
    half = n >> 1
    for c in range(half):
        bit = 1 << c
        total += dfs(1, bit, (bit << 1) & full, bit >> 1)
    total <<= 1

    if n & 1:
        bit = 1 << half
        total += dfs(1, bit, (bit << 1) & full, bit >> 1)
    return total


def _solve_consecutive_blocked(n: int, row_allowed: list[int], symmetric: bool) -> int:
    """Bitwise backtracking in consecutive row order 0..n-1 with blocked masks."""
    full = (1 << n) - 1
    rb = [full ^ m for m in row_allowed]
    last_blocked = rb[n - 1]
    bits_tbl = _BITS12

    if 6 <= n <= 12:
        r_stop = n - 5
        rb_a = rb[r_stop + 1]
        rb_b = rb[r_stop + 2]
        rb_c = rb[r_stop + 3]

        def dfs_u4(r: int, cols: int, d1: int, d2: int) -> int:
            avail = full ^ (cols | d1 | d2 | rb[r])
            if r == r_stop:
                cnt = 0
                for b in bits_tbl[avail]:
                    c0 = cols | b
                    nd1_0 = ((d1 | b) << 1) & full
                    nd2_0 = (d2 | b) >> 1
                    for b0 in bits_tbl[full ^ (c0 | nd1_0 | nd2_0 | rb_a)]:
                        c1 = c0 | b0
                        nd1_1 = ((nd1_0 | b0) << 1) & full
                        nd2_1 = (nd2_0 | b0) >> 1
                        for b1 in bits_tbl[full ^ (c1 | nd1_1 | nd2_1 | rb_b)]:
                            c2 = c1 | b1
                            nd1_2 = ((nd1_1 | b1) << 1) & full
                            nd2_2 = (nd2_1 | b1) >> 1
                            for b2 in bits_tbl[full ^ (c2 | nd1_2 | nd2_2 | rb_c)]:
                                if not ((full ^ (c2 | b2)) & (last_blocked | ((nd1_2 | b2) << 1) | ((nd2_2 | b2) >> 1))):
                                    cnt += 1
                return cnt
            cnt = 0
            nr = r + 1
            for b in bits_tbl[avail]:
                cnt += dfs_u4(nr, cols | b, ((d1 | b) << 1) & full, (d2 | b) >> 1)
            return cnt

        if symmetric:
            total = 0
            half = n >> 1
            row0 = row_allowed[0]
            for c in range(half):
                bit = 1 << c
                if row0 & bit:
                    total += dfs_u4(1, bit, (bit << 1) & full, bit >> 1)
            total <<= 1
            if n & 1:
                bit = 1 << half
                if row0 & bit:
                    total += dfs_u4(1, bit, (bit << 1) & full, bit >> 1)
            return total

        return dfs_u4(0, 0, 0, 0)

    penult = n - 2

    def dfs(r: int, cols: int, d1: int, d2: int) -> int:
        avail = full ^ (cols | d1 | d2 | rb[r])
        if not avail:
            return 0
        if r == penult:
            cnt = 0
            while avail:
                bit = avail & -avail
                avail ^= bit
                last_col = full ^ (cols | bit)
                if not (last_col & (last_blocked | ((d1 | bit) << 1) | ((d2 | bit) >> 1))):
                    cnt += 1
            return cnt
        cnt = 0
        nr = r + 1
        while avail:
            bit = avail & -avail
            avail ^= bit
            cnt += dfs(nr, cols | bit, ((d1 | bit) << 1) & full, (d2 | bit) >> 1)
        return cnt

    if symmetric:
        total = 0
        half = n >> 1
        row0 = row_allowed[0]
        for c in range(half):
            bit = 1 << c
            if row0 & bit:
                total += dfs(1, bit, (bit << 1) & full, bit >> 1)
        total <<= 1
        if n & 1:
            bit = 1 << half
            if row0 & bit:
                total += dfs(1, bit, (bit << 1) & full, bit >> 1)
        return total

    return dfs(0, 0, 0, 0)


def _solve_mrv_blocked(n: int, row_allowed: list[int], order: list[int]) -> int:
    """Bitwise backtracking following static MRV row order."""
    full = (1 << n) - 1
    n1 = n - 1
    bits_tbl = _BITS12

    if 6 <= n <= 12:
        r_stop = n - 4
        rA, rB, rC, rD = order[n - 4], order[n - 3], order[n - 2], order[n - 1]
        riA, riB, riC, riD = n1 - rA, n1 - rB, n1 - rC, n1 - rD
        aA, aB, aC = row_allowed[rA], row_allowed[rB], row_allowed[rC]
        lb = full ^ row_allowed[rD]
        ord_a = [row_allowed[r] for r in order]
        ord_ri = [n1 - r for r in order]

        def dfs_mrv(d: int, cols: int, d1: int, d2: int) -> int:
            if d == r_stop:
                avail = aA & ~(cols | (d1 >> rA) | (d2 >> riA))
                cnt = 0
                for b in bits_tbl[avail]:
                    c1 = cols | b
                    nd1_1 = d1 | (b << rA)
                    nd2_1 = d2 | (b << riA)
                    for b1 in bits_tbl[aB & ~(c1 | (nd1_1 >> rB) | (nd2_1 >> riB))]:
                        c2 = c1 | b1
                        nd1_2 = nd1_1 | (b1 << rB)
                        nd2_2 = nd2_1 | (b1 << riB)
                        for b2 in bits_tbl[aC & ~(c2 | (nd1_2 >> rC) | (nd2_2 >> riC))]:
                            c3 = c2 | b2
                            nd1_3 = nd1_2 | (b2 << rC)
                            nd2_3 = nd2_2 | (b2 << riC)
                            if not ((full ^ c3) & (lb | (nd1_3 >> rD) | (nd2_3 >> riD))):
                                cnt += 1
                return cnt
            r = order[d]
            ri = ord_ri[d]
            avail = ord_a[d] & ~(cols | (d1 >> r) | (d2 >> ri))
            cnt = 0
            nd = d + 1
            for b in bits_tbl[avail]:
                cnt += dfs_mrv(nd, cols | b, d1 | (b << r), d2 | (b << ri))
            return cnt

        return dfs_mrv(0, 0, 0, 0)

    penult = n - 2
    r_penult = order[penult]
    r_penult_inv = n1 - r_penult
    r_last = order[n1]
    r_last_inv = n1 - r_last
    last_blocked = full ^ row_allowed[r_last]

    allowed_ord = [row_allowed[r] for r in order]
    inv_ord = [n1 - r for r in order]

    def dfs(depth: int, cols: int, d1: int, d2: int) -> int:
        if depth == penult:
            avail = allowed_ord[penult] & ~(cols | (d1 >> r_penult) | (d2 >> r_penult_inv))
            cnt = 0
            while avail:
                bit = avail & -avail
                avail ^= bit
                last_col = full ^ (cols | bit)
                nd1 = d1 | (bit << r_penult)
                nd2 = d2 | (bit << r_penult_inv)
                if not (last_col & (last_blocked | (nd1 >> r_last) | (nd2 >> r_last_inv))):
                    cnt += 1
            return cnt

        r = order[depth]
        ri = inv_ord[depth]
        avail = allowed_ord[depth] & ~(cols | (d1 >> r) | (d2 >> ri))
        if not avail:
            return 0
        cnt = 0
        nd = depth + 1
        while avail:
            bit = avail & -avail
            avail ^= bit
            cnt += dfs(nd, cols | bit, d1 | (bit << r), d2 | (bit << ri))
        return cnt

    return dfs(0, 0, 0, 0)


def _is_horizontally_symmetric(n: int, row_allowed: list[int]) -> bool:
    for mask in row_allowed:
        for c in range(n >> 1):
            b1 = (mask >> c) & 1
            b2 = (mask >> (n - 1 - c)) & 1
            if b1 != b2:
                return False
    return True


def count_nqueens(n: int, blocked: list[tuple[int, int]] | set[tuple[int, int]]) -> int:
    """Exact solution count for N-Queens with optional blocked cells."""
    if n <= 0:
        return 0
    if n == 1:
        return 0 if (0, 0) in blocked else 1
    if not blocked:
        return _solve_empty(n)

    full = (1 << n) - 1
    row_allowed = [full] * n
    col_allowed = [full] * n
    for r, c in blocked:
        if 0 <= r < n and 0 <= c < n:
            row_allowed[r] &= ~(1 << c)
            col_allowed[c] &= ~(1 << r)

    for m in row_allowed:
        if m == 0:
            return 0
    for m in col_allowed:
        if m == 0:
            return 0

    if n == 2 or n == 3:
        return 0

    # Transpose if columns have tighter constraints than rows
    row_counts = [m.bit_count() for m in row_allowed]
    col_counts = [m.bit_count() for m in col_allowed]
    if sorted(col_counts) < sorted(row_counts):
        row_allowed = col_allowed
        row_counts = col_counts

    min_cnt = min(row_counts)
    symmetric = _is_horizontally_symmetric(n, row_allowed)
    # Use consecutive solver unless a row is tightly constrained (where MRV prunes heavily)
    if symmetric or min_cnt > max(2, n // 2):
        if not symmetric and row_counts[-1] < row_counts[0]:
            row_allowed = list(reversed(row_allowed))
        return _solve_consecutive_blocked(n, row_allowed, symmetric)

    order = sorted(range(n), key=lambda r: row_counts[r])
    return _solve_mrv_blocked(n, row_allowed, order)


def main() -> None:
    text = sys.stdin.read()
    if not text.strip():
        return
    n, blocked = parse_input(text)
    if n <= 0:
        return
    sys.stdout.write(f"{count_nqueens(n, blocked)}\n")


if __name__ == "__main__":
    main()
