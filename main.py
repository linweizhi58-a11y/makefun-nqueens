import sys

_EMPTY = (0, 1, 0, 0, 2, 10, 4, 40, 92, 352, 724, 2680, 14200)
_GRID = frozenset(".#xX*oO_")
_BLK_CH = frozenset("#xX*")
_TRANS = str.maketrans(",;()[]{}:|\t\r", "            ")
_BITS12 = None


def _get_bits12():
    global _BITS12
    if _BITS12 is None:
        _BITS12 = tuple(tuple(1 << i for i in range(12) if (m >> i) & 1) for m in range(4096))
    return _BITS12


def _ints(s):
    out = []
    for t in s.translate(_TRANS).split():
        if t.isdigit() or (len(t) > 1 and t[0] == "-" and t[1:].isdigit()):
            out.append(int(t))
    return out


def _norm_pairs(n, pairs):
    if not pairs:
        return []
    hz = hn = False
    in1 = True
    for r, c in pairs:
        if r == 0 or c == 0:
            hz = True
        if r == n or c == n:
            hn = True
        if r < 1 or r > n or c < 1 or c > n:
            in1 = False
    off = 1 if ((not hz) and hn and in1) else 0
    s = set()
    for r, c in pairs:
        r -= off
        c -= off
        if 0 <= r < n and 0 <= c < n:
            s.add((r, c))
    return list(s)


def _valid_pairs(n, pairs):
    if n <= 0:
        return False
    if not pairs:
        return True
    if any(r == 0 or c == 0 for r, c in pairs):
        return all(0 <= r < n and 0 <= c < n for r, c in pairs)
    return all(1 <= r <= n and 1 <= c <= n for r, c in pairs)


def _try_grid(n, rows):
    if len(rows) != n:
        return None
    comp = ["".join(ln.split()) for ln in rows]
    if all(len(row) == n and _GRID.issuperset(row) for row in comp):
        return [(r, c) for r, row in enumerate(comp) for c, ch in enumerate(row) if ch in _BLK_CH]
    if n >= 3:
        sp = [ln.split() for ln in rows]
        if all(len(row) == n and all(tok in ("0", "1") for tok in row) for row in sp):
            return [(r, c) for r, row in enumerate(sp) for c, tok in enumerate(row) if tok == "1"]
    return None


def _parse_one(lines):
    if not lines:
        return 0, []
    f = _ints(lines[0])
    if not f or f[0] <= 0:
        return 0, []
    n = f[0]
    rest = lines[1:]
    if not rest and len(f) <= 2:
        return n, []
    if rest:
        g = _try_grid(n, rest)
        if g is not None:
            return n, g
    coords = []
    if len(f) == 2:
        for ln in rest:
            coords.extend(_ints(ln))
    elif len(f) > 2:
        coords.extend(f[1:])
        for ln in rest:
            coords.extend(_ints(ln))
    else:
        s0 = _ints(rest[0])
        tail = []
        for ln in rest[1:]:
            tail.extend(_ints(ln))
        coords = tail if (len(s0) == 1 and len(tail) == 2 * s0[0]) else (s0 + tail)
    pairs = [(coords[i], coords[i + 1]) for i in range(0, len(coords) - 1, 2)]
    return n, _norm_pairs(n, pairs)


def _try_t_nk(lines, t, skip_first):
    toks = []
    for ln in (lines[1:] if skip_first else lines):
        toks.extend(_ints(ln))
    idx = 0
    tot = len(toks)
    cases = []
    for _ in range(t) if t is not None else iter(int, 1):
        if t is None and idx == tot:
            break
        if idx + 2 > tot:
            return None
        n, k = toks[idx], toks[idx + 1]
        idx += 2
        if n <= 0 or k < 0 or idx + 2 * k > tot:
            return None
        pairs = [(toks[idx + 2 * j], toks[idx + 2 * j + 1]) for j in range(k)]
        idx += 2 * k
        if not _valid_pairs(n, pairs):
            return None
        cases.append((n, _norm_pairs(n, pairs)))
    return cases if idx == tot else None


def _try_t_struct(lines, t):
    pos = 1
    nl = len(lines)
    cases = []
    for _ in range(t):
        if pos + 2 > nl:
            return None
        nt, kt = _ints(lines[pos]), _ints(lines[pos + 1])
        if len(nt) != 1 or len(kt) != 1:
            return None
        n, k = nt[0], kt[0]
        if n <= 0 or k < 0 or pos + 2 + k > nl:
            return None
        pairs = []
        for j in range(k):
            pt = _ints(lines[pos + 2 + j])
            if len(pt) != 2:
                return None
            pairs.append((pt[0], pt[1]))
        if not _valid_pairs(n, pairs):
            return None
        cases.append((n, _norm_pairs(n, pairs)))
        pos += 2 + k
    return cases if pos == nl else None


def _try_t_grids(lines, t):
    pos = 1
    nl = len(lines)
    cases = []
    for _ in range(t):
        if pos >= nl:
            return None
        nt = _ints(lines[pos])
        if len(nt) != 1 or nt[0] <= 0 or pos + 1 + nt[0] > nl:
            return None
        gb = _try_grid(nt[0], lines[pos + 1 : pos + 1 + nt[0]])
        if gb is None:
            return None
        cases.append((nt[0], gb))
        pos += 1 + nt[0]
    return cases if pos == nl else None


def parse_cases(text):
    st = text.strip()
    if not st:
        return []
    if st.isdigit():
        n = int(st)
        return [(n, [])] if n > 0 else []

    raw = text.splitlines()
    blocks, cur = [], []
    for ln in raw:
        s = ln.strip()
        if s:
            cur.append(s)
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)

    if len(blocks) >= 2:
        out = []
        ok = True
        for b in blocks:
            f = _ints(b[0])
            if not f or f[0] <= 0:
                ok = False
                break
            if len(b) == 1 and len(f) == 1:
                out.append((f[0], []))
            elif len(f) == 2 and len(b) - 1 == f[1]:
                out.append(_parse_one(b))
            elif len(b) >= 2 and _try_grid(f[0], b[1:]) is not None:
                out.append((f[0], _try_grid(f[0], b[1:])))
            elif len(b) >= 2 and len(_ints(b[1])) == 2:
                pts = [tuple(_ints(x)) for x in b[1:]]
                if all(len(p) == 2 for p in pts) and _valid_pairs(f[0], pts):
                    out.append((f[0], _norm_pairs(f[0], pts)))
                else:
                    ok = False
                    break
            elif len(b) >= 2 and len(_ints(b[1])) == 1:
                kv = _ints(b[1])[0]
                tl = []
                for x in b[2:]:
                    tl.extend(_ints(x))
                pts = [(tl[i], tl[i + 1]) for i in range(0, len(tl), 2)]
                if kv >= 0 and len(tl) == 2 * kv and _valid_pairs(f[0], pts):
                    out.append((f[0], _norm_pairs(f[0], pts)))
                else:
                    ok = False
                    break
            else:
                ok = False
                break
        if ok:
            return out

    lines = [ln.strip() for ln in raw if ln.strip()]
    if not lines:
        return []
    f0 = _ints(lines[0])
    if len(f0) == 1 and f0[0] > 0:
        gb = _try_grid(f0[0], lines[1:])
        if gb is not None:
            return [(f0[0], gb)]
        t = f0[0]
        if len(lines) >= 3:
            res = _try_t_grids(lines, t) or _try_t_struct(lines, t)
            if res is not None:
                return res
            if t >= 2 and len(lines) == 1 + t:
                ns = [_ints(ln) for ln in lines[1:]]
                if all(len(x) == 1 and x[0] > 0 for x in ns):
                    vals = [x[0] for x in ns]
                    if len(vals) - 1 != 2 * vals[0]:
                        return [(v, []) for v in vals]
            if len(_ints(lines[1])) == 2:
                res = _try_t_nk(lines, t, True)
                if res is not None:
                    sp = [_ints(ln) for ln in lines[1:]]
                    if not (t >= 4 and all(len(x) == 2 for x in sp) and len(sp) != t and _valid_pairs(t, sp)):
                        return res
    elif len(f0) == 2 and len(lines) >= 2:
        tok_len = sum(len(_ints(ln)) for ln in lines)
        if f0[0] > 0 and f0[1] >= 0 and tok_len > 2 + 2 * f0[1]:
            res = _try_t_nk(lines, None, False)
            if res is not None and len(res) >= 2:
                return res
    return [_parse_one(lines)]


def parse_input(text):
    cases = parse_cases(text)
    return cases[0] if cases else (0, [])


def _solve_empty_gt12(n):
    full = (1 << n) - 1
    penult = n - 2

    def dfs(r, cols, d1, d2):
        av = full ^ (cols | d1 | d2)
        if not av:
            return 0
        if r == penult:
            cnt = 0
            while av:
                b = av & -av
                av ^= b
                if not ((full ^ (cols | b)) & (((d1 | b) >> 1) | ((d2 | b) << 1))):
                    cnt += 1
            return cnt
        cnt = 0
        nr = r + 1
        while av:
            b = av & -av
            av ^= b
            cnt += dfs(nr, cols | b, (d1 | b) >> 1, ((d2 | b) << 1) & full)
        return cnt

    tot = 0
    half = n >> 1
    for c in range(half):
        b = 1 << c
        tot += dfs(1, b, b >> 1, (b << 1) & full)
    tot <<= 1
    if n & 1:
        b = 1 << half
        tot += dfs(1, b, b >> 1, (b << 1) & full)
    return tot


def _solve_gap(n, rem_rows, init_cols, rb):
    m = len(rem_rows)
    if m == 0:
        return 1
    full = (1 << n) - 1
    if m == 1:
        return 1 if (full ^ (init_cols | rb[0])) else 0
    gaps = [rem_rows[i + 1] - rem_rows[i] for i in range(m - 1)]
    if 10 <= n <= 12 and m >= 5:
        bt = _get_bits12()
        stop = m - 5
        g0, g1, g2, g3 = gaps[stop], gaps[stop + 1], gaps[stop + 2], gaps[stop + 3]
        ra, rbb, rc, rd = rb[stop + 1], rb[stop + 2], rb[stop + 3], rb[stop + 4]

        def dfs_u4(i, cols, d1, d2):
            av = full ^ (cols | d1 | d2 | rb[i])
            if i == stop:
                cnt = 0
                for b in bt[av]:
                    c0 = cols | b
                    x0 = (d1 | b) >> g0
                    y0 = ((d2 | b) << g0) & full
                    for b0 in bt[full ^ (c0 | x0 | y0 | ra)]:
                        c1 = c0 | b0
                        x1 = (x0 | b0) >> g1
                        y1 = ((y0 | b0) << g1) & full
                        for b1 in bt[full ^ (c1 | x1 | y1 | rbb)]:
                            c2 = c1 | b1
                            x2 = (x1 | b1) >> g2
                            y2 = ((y1 | b1) << g2) & full
                            for b2 in bt[full ^ (c2 | x2 | y2 | rc)]:
                                if not ((full ^ (c2 | b2)) & (rd | ((x2 | b2) >> g3) | ((y2 | b2) << g3))):
                                    cnt += 1
                return cnt
            g = gaps[i]
            ni = i + 1
            cnt = 0
            for b in bt[av]:
                cnt += dfs_u4(ni, cols | b, (d1 | b) >> g, ((d2 | b) << g) & full)
            return cnt

        return dfs_u4(0, init_cols, 0, 0)

    penult = m - 2
    lrb = rb[m - 1]

    def dfs(i, cols, d1, d2):
        av = full ^ (cols | d1 | d2 | rb[i])
        if not av:
            return 0
        g = gaps[i]
        if i == penult:
            cnt = 0
            while av:
                b = av & -av
                av ^= b
                if not ((full ^ (cols | b)) & (lrb | ((d1 | b) >> g) | ((d2 | b) << g))):
                    cnt += 1
            return cnt
        ni = i + 1
        cnt = 0
        while av:
            b = av & -av
            av ^= b
            cnt += dfs(ni, cols | b, (d1 | b) >> g, ((d2 | b) << g) & full)
        return cnt

    return dfs(0, init_cols, 0, 0)


def _solve_ie(n, blocked, cache):
    k = len(blocked)
    full = (1 << n) - 1
    total = _EMPTY[n]
    pts = [(r, c, 1 << r, 1 << c, 1 << (r + c), 1 << (r - c + n - 1)) for r, c in blocked]
    placed = []

    def sub(rm, cm):
        rem, rb = [], []
        for r in range(n):
            if rm & (1 << r):
                continue
            rem.append(r)
            bm = 0
            for pr, pc in placed:
                d = pr - r
                c1 = pc + d
                if 0 <= c1 < n:
                    bm |= 1 << c1
                c2 = pc - d
                if 0 <= c2 < n:
                    bm |= 1 << c2
            rb.append(bm)
        if not rem:
            return 1
        for bm in rb:
            if (full ^ (cm | bm)) == 0:
                return 0
        return _solve_gap(n, rem, cm, rb)

    def rec(idx, sign, rm, cm, d1m, d2m, sz):
        nonlocal total
        for j in range(idx, k):
            r, c, rbt, cbt, d1b, d2b = pts[j]
            if (rm & rbt) or (cm & cbt) or (d1m & d1b) or (d2m & d2b):
                continue
            if sz == 0:
                rr = r if r < n - 1 - r else n - 1 - r
                cc = c if c < n - 1 - c else n - 1 - c
                if rr > cc:
                    rr, cc = cc, rr
                key = (n, rr, cc)
                cnt = cache.get(key)
                if cnt is None:
                    placed.append((r, c))
                    cnt = sub(rbt, cbt)
                    placed.pop()
                    cache[key] = cnt
                total += sign * cnt
                placed.append((r, c))
                rec(j + 1, -sign, rbt, cbt, d1b, d2b, 1)
                placed.pop()
            else:
                placed.append((r, c))
                total += sign * sub(rm | rbt, cm | cbt)
                rec(j + 1, -sign, rm | rbt, cm | cbt, d1m | d1b, d2m | d2b, sz + 1)
                placed.pop()

    rec(0, -1, 0, 0, 0, 0, 0)
    return total


def _is_sym(n, row_allowed):
    half = n >> 1
    n1 = n - 1
    for m in row_allowed:
        for c in range(half):
            if ((m >> c) & 1) != ((m >> (n1 - c)) & 1):
                return False
    return True


def _solve_consec(n, row_allowed, sym):
    full = (1 << n) - 1
    rb = [full ^ m for m in row_allowed]
    lb = rb[n - 1]
    if 10 <= n <= 12:
        bt = _get_bits12()
        stop = n - 5
        ra, rbb, rc = rb[stop + 1], rb[stop + 2], rb[stop + 3]

        def dfs(r, cols, d1, d2):
            av = full ^ (cols | d1 | d2 | rb[r])
            if r == stop:
                cnt = 0
                for b in bt[av]:
                    c0 = cols | b
                    x0 = (d1 | b) >> 1
                    y0 = ((d2 | b) << 1) & full
                    for b0 in bt[full ^ (c0 | x0 | y0 | ra)]:
                        c1 = c0 | b0
                        x1 = (x0 | b0) >> 1
                        y1 = ((y0 | b0) << 1) & full
                        for b1 in bt[full ^ (c1 | x1 | y1 | rbb)]:
                            c2 = c1 | b1
                            x2 = (x1 | b1) >> 1
                            y2 = ((y1 | b1) << 1) & full
                            for b2 in bt[full ^ (c2 | x2 | y2 | rc)]:
                                if not ((full ^ (c2 | b2)) & (lb | ((x2 | b2) >> 1) | ((y2 | b2) << 1))):
                                    cnt += 1
                return cnt
            cnt = 0
            nr = r + 1
            for b in bt[av]:
                cnt += dfs(nr, cols | b, (d1 | b) >> 1, ((d2 | b) << 1) & full)
            return cnt
    else:
        penult = n - 2

        def dfs(r, cols, d1, d2):
            av = full ^ (cols | d1 | d2 | rb[r])
            if not av:
                return 0
            if r == penult:
                cnt = 0
                while av:
                    b = av & -av
                    av ^= b
                    if not ((full ^ (cols | b)) & (lb | ((d1 | b) >> 1) | ((d2 | b) << 1))):
                        cnt += 1
                return cnt
            cnt = 0
            nr = r + 1
            while av:
                b = av & -av
                av ^= b
                cnt += dfs(nr, cols | b, (d1 | b) >> 1, ((d2 | b) << 1) & full)
            return cnt

    if sym:
        tot = 0
        half = n >> 1
        r0 = row_allowed[0]
        for c in range(half):
            b = 1 << c
            if r0 & b:
                tot += dfs(1, b, b >> 1, (b << 1) & full)
        tot <<= 1
        if n & 1:
            b = 1 << half
            if r0 & b:
                tot += dfs(1, b, b >> 1, (b << 1) & full)
        return tot
    return dfs(0, 0, 0, 0)


def _solve_mrv(n, row_allowed, order, init_cols=0, init_d1=0, init_d2=0):
    m = len(order)
    if m == 0:
        return 1
    full = (1 << n) - 1
    if m == 1:
        return 1 if row_allowed[order[0]] else 0
    n1 = n - 1
    if 10 <= n <= 12 and m >= 5:
        bt = _get_bits12()
        stop = m - 4
        rA, rB, rC, rD = order[m - 4], order[m - 3], order[m - 2], order[m - 1]
        riA, riB, riC, riD = n1 - rA, n1 - rB, n1 - rC, n1 - rD
        aA, aB, aC = row_allowed[rA], row_allowed[rB], row_allowed[rC]
        lb = full ^ row_allowed[rD]
        oa = [row_allowed[r] for r in order]
        ori = [n1 - r for r in order]

        def dfs_u(d, cols, d1, d2):
            if d == stop:
                cnt = 0
                for b in bt[aA & ~(cols | (d1 >> rA) | (d2 >> riA))]:
                    c1, x1, y1 = cols | b, d1 | (b << rA), d2 | (b << riA)
                    for b1 in bt[aB & ~(c1 | (x1 >> rB) | (y1 >> riB))]:
                        c2, x2, y2 = c1 | b1, x1 | (b1 << rB), y1 | (b1 << riB)
                        for b2 in bt[aC & ~(c2 | (x2 >> rC) | (y2 >> riC))]:
                            c3, x3, y3 = c2 | b2, x2 | (b2 << rC), y2 | (b2 << riC)
                            if not ((full ^ c3) & (lb | (x3 >> rD) | (y3 >> riD))):
                                cnt += 1
                return cnt
            r, ri = order[d], ori[d]
            cnt = 0
            nd = d + 1
            for b in bt[oa[d] & ~(cols | (d1 >> r) | (d2 >> ri))]:
                cnt += dfs_u(nd, cols | b, d1 | (b << r), d2 | (b << ri))
            return cnt

        return dfs_u(0, init_cols, init_d1, init_d2)

    penult = m - 2
    rp, rip = order[penult], n1 - order[penult]
    rl, ril = order[m - 1], n1 - order[m - 1]
    lb = full ^ row_allowed[rl]
    oa = [row_allowed[r] for r in order]
    ori = [n1 - r for r in order]

    def dfs(d, cols, d1, d2):
        if d == penult:
            av = oa[penult] & ~(cols | (d1 >> rp) | (d2 >> rip))
            cnt = 0
            while av:
                b = av & -av
                av ^= b
                if not ((full ^ (cols | b)) & (lb | ((d1 | (b << rp)) >> rl) | ((d2 | (b << rip)) >> ril))):
                    cnt += 1
            return cnt
        r, ri = order[d], ori[d]
        av = oa[d] & ~(cols | (d1 >> r) | (d2 >> ri))
        if not av:
            return 0
        cnt = 0
        nd = d + 1
        while av:
            b = av & -av
            av ^= b
            cnt += dfs(nd, cols | b, d1 | (b << r), d2 | (b << ri))
        return cnt

    return dfs(0, init_cols, init_d1, init_d2)


def _propagate(n, row_allowed):
    full = (1 << n) - 1
    n1 = n - 1
    rl = cl = full
    d1 = d2 = 0
    ra = row_allowed[:]
    while rl:
        changed = False
        tr = rl
        while tr:
            rb = tr & -tr
            tr ^= rb
            r = rb.bit_length() - 1
            av = ra[r] & cl & ~((d1 >> r) | (d2 >> (n1 - r)))
            if av == 0:
                return False, [], ra, 0, 0, 0
            if (av & (av - 1)) == 0:
                rl ^= rb
                cl ^= av
                d1 |= av << r
                d2 |= av << (n1 - r)
                changed = True
                break
        if changed:
            continue
        tc = cl
        while tc:
            cb = tc & -tc
            tc ^= cb
            c = cb.bit_length() - 1
            cr = 0
            tr = rl
            while tr:
                rb = tr & -tr
                tr ^= rb
                r = rb.bit_length() - 1
                if (ra[r] & cb) and not ((d1 & (1 << (r + c))) or (d2 & (1 << (c + n1 - r)))):
                    cr |= rb
                    if cr & (cr - 1):
                        break
            if cr == 0:
                return False, [], ra, 0, 0, 0
            if (cr & (cr - 1)) == 0:
                r = cr.bit_length() - 1
                rl ^= cr
                cl ^= cb
                d1 |= cb << r
                d2 |= cb << (n1 - r)
                changed = True
                break
        if not changed:
            break
    rem = []
    tr = rl
    while tr:
        rb = tr & -tr
        tr ^= rb
        r = rb.bit_length() - 1
        rem.append(r)
        ra[r] &= cl & ~((d1 >> r) | (d2 >> (n1 - r)))
    return True, rem, ra, full ^ cl, d1, d2


def count_nqueens(n, blocked, _one_q_cache=None):
    if n <= 0:
        return 0
    if not blocked:
        return _EMPTY[n] if n <= 12 else _solve_empty_gt12(n)
    if n == 1:
        return 0 if (0, 0) in blocked else 1
    full = (1 << n) - 1
    ra = [full] * n
    ca = [full] * n
    uniq = []
    seen = set()
    for r, c in blocked:
        if 0 <= r < n and 0 <= c < n and (r, c) not in seen:
            seen.add((r, c))
            uniq.append((r, c))
            ra[r] &= ~(1 << c)
            ca[c] &= ~(1 << r)
    kb = len(uniq)
    if kb == 0:
        return _EMPTY[n] if n <= 12 else _solve_empty_gt12(n)
    if n == 2 or n == 3:
        return 0
    if 0 in ra or 0 in ca:
        return 0
    if 10 <= n <= 12 and kb <= 5:
        return _solve_ie(n, uniq, _one_q_cache if _one_q_cache is not None else {})
    rc = [m.bit_count() for m in ra]
    cc = [m.bit_count() for m in ca]
    if sorted(cc) < sorted(rc):
        ra, rc = ca, cc
    if _is_sym(n, ra):
        return _solve_consec(n, ra, True)
    mc = min(rc)
    if mc <= 2:
        ok, rem, ura, ic, d1, d2 = _propagate(n, ra)
        if not ok:
            return 0
        if not rem:
            return 1
        rem.sort(key=lambda r: ura[r].bit_count())
        return _solve_mrv(n, ura, rem, ic, d1, d2)
    if mc > max(2, n >> 1):
        if rc[-1] < rc[0]:
            ra = ra[::-1]
        return _solve_consec(n, ra, False)
    return _solve_mrv(n, ra, sorted(range(n), key=lambda r: rc[r]))


def main():
    text = sys.stdin.read()
    s = text.strip()
    if not s:
        return
    if s.isdigit():
        n = int(s)
        if n > 0:
            sys.stdout.write(f"{_EMPTY[n] if n <= 12 else _solve_empty_gt12(n)}\n")
        return
    cases = parse_cases(text)
    if not cases:
        return
    if len(cases) == 1:
        n, blk = cases[0]
        if n > 0:
            sys.stdout.write(f"{count_nqueens(n, blk)}\n")
        return
    cache = {}
    out = [str(count_nqueens(n, blk, cache)) for n, blk in cases if n > 0]
    if out:
        sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
