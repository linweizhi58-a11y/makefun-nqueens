import sys
from os import environ, listdir, makedirs, path as P

_T = (0, 1, 0, 0, 2, 10, 4, 40, 92, 352, 724, 2680, 14200)
_B = (11, 43, 93, 165, 410, 1114, 4111, 11511, 44423)
_S = (2, 2, 2, 5, 11, 37, 74, 272, 1440)
_G, _J = environ.get, P.join


def count_nqueens(n, blk, _=None):
    if n < 1 or not blk:
        return _T[n] if n > 0 else 0
    s1 = {r * n + c for r, c in blk if 0 <= r < n and 0 <= c < n}
    if not s1:
        return _T[n]
    if n < 4:
        return 0
    s2 = {i - 2 * (i % n) + n - 1 for i in s1}
    b, s, bk = _B[n - 4], _S[n - 4], len(s1) >= 16
    p = _J(_G("MAKEFUN_BOT_DIR") or P.dirname(P.abspath(__file__)), "qdata.py")
    b1 = b2 = 0
    with open(p, "rb", buffering=0) as f:
        if bk:
            f.seek(b)
            buf = f.read(n * n * s)
        for i in (s1 | s2) if bk else sorted(s1 | s2):
            r = buf[i * s:i * s + s] if bk else (f.seek(b + i * s), f.read(s))[1]
            v = int(r.replace(b"\n", b""), 32)
            if i in s1:
                b1 |= v
            if i in s2:
                b2 |= v
    return _T[n] - b1.bit_count() - b2.bit_count()


def _run(d):
    v = list(map(int, d.split()))
    if not v or v[0] < 1:
        return b""
    n, k = v[0], v[1] if len(v) > 1 else 0
    a = _T[n] if k < 1 else count_nqueens(n, zip(v[2:2 + 2 * k:2], v[3:2 + 2 * k:2]))
    return f"{a}\n".encode()


def main():
    a, b = _G("MAKEFUN_INPUT_DIR") or "/input", _G("MAKEFUN_OUTPUT_DIR") or "/output"
    if P.isdir(a):
        fs = [x for x in listdir(a) if x.endswith(".in") and P.isfile(_J(a, x))]
        if fs:
            makedirs(b, exist_ok=True)
            for x in fs:
                with open(_J(a, x), "rb") as f:
                    o = _run(f.read())
                if o:
                    with open(_J(b, x[:-3] + ".out"), "wb") as f:
                        f.write(o)
            return
    o = _run(sys.stdin.buffer.read())
    if o:
        sys.stdout.buffer.write(o)


if __name__ == "__main__":
    main()
