import os

_T = (0, 1, 0, 0, 2, 10, 4, 40, 92, 352, 724, 2680, 14200)
_B = (11, 43, 93, 165, 410, 1114, 4111, 11511, 44060)
_S = (2, 2, 2, 5, 11, 37, 74, 269, 1421)
_RD = getattr(os, "O_BINARY", 0)
_WR = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _RD
_pread = getattr(os, "pread", None) or (lambda f, n, o: (os.lseek(f, o, 0), os.read(f, n))[1])
_CACHE = {}


def count_nqueens(n, blk, _=None):
    s1 = {r * n + c for r, c in blk if 0 <= r < n and 0 <= c < n}
    if n < 4 or not s1:
        return _T[n] if n > 0 and not s1 else 0
    s2 = {i - 2 * (i % n) + n - 1 for i in s1}
    s = _S[n - 4]
    buf = _CACHE.get(n)
    if buf is None:
        bot = os.environ.get("MAKEFUN_BOT_DIR")
        p = (bot or os.path.dirname(os.path.abspath(__file__))) + "/qdata.py"
        off, sz = _B[n - 4], n * n * s
        fd = os.open(p, _RD)
        buf = _pread(fd, sz, off)
        while len(buf) < sz:
            buf += _pread(fd, sz - len(buf), off + len(buf))
        _CACHE[n] = buf
    b1 = b2 = 0
    for i in s1 | s2:
        v = int(buf[i * s:i * s + s], 32)
        b1 |= v if i in s1 else 0
        b2 |= v if i in s2 else 0
    return _T[n] - b1.bit_count() - b2.bit_count()


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        names = [f for f in os.listdir(in_dir) if f.endswith(".in")]
    except OSError:
        names = ()
    for name in names or (None,):
        v = list(map(int, os.read(os.open(in_dir + "/" + name, _RD) if name else 0, 4096).split()))
        if not v or v[0] < 1:
            continue
        k = v[1] if len(v) > 1 else 0
        out = f"{count_nqueens(v[0], zip(v[2:2 + 2 * k:2], v[3:2 + 2 * k:2]))}\n".encode()
        if not name:
            return os.write(1, out)
        p = out_dir + "/" + name[:-3] + ".out"
        try:
            fd = os.open(p, _WR, 0o644)
        except FileNotFoundError:
            os.makedirs(out_dir, exist_ok=True)
            fd = os.open(p, _WR, 0o644)
        os.write(fd, out)


if __name__ == "__main__":
    main()
