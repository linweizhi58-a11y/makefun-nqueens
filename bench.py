import os
import platform
import random
import subprocess
import sys
import tempfile
import time

from main import count_nqueens


KNOWN_EMPTY_COUNTS = {
    1: 1,
    2: 0,
    3: 0,
    4: 2,
    5: 10,
    6: 4,
    7: 40,
    8: 92,
    9: 352,
    10: 724,
    11: 2680,
    12: 14200,
}

OFFICIAL_SAMPLES = [
    ("sample1", b"8\n0\n", b"92\n"),
    ("sample2", b"4\n1\n0 1\n", b"1\n"),
    ("sample3", b"3\n0\n", b"0\n"),
    ("sample4", b"1\n1\n0 0\n", b"0\n"),
    ("sample5", b"12\n3\n0 11\n9 10\n11 0\n", b"12023\n"),
]


def naive_reference_count(n: int, blocked: list[tuple[int, int]]) -> int:
    blocked_set = set(blocked)
    cols = [False] * n
    d1 = [False] * (2 * n)
    d2 = [False] * (2 * n)

    def dfs(r: int) -> int:
        if r == n:
            return 1
        tot = 0
        for c in range(n):
            if (r, c) in blocked_set or cols[c] or d1[r + c] or d2[r - c + n]:
                continue
            cols[c] = d1[r + c] = d2[r - c + n] = True
            tot += dfs(r + 1)
            cols[c] = d1[r + c] = d2[r - c + n] = False
        return tot

    return dfs(0)


def test_official_file_mode() -> None:
    main_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
    print("=== Official 5 samples (MAKEFUN_INPUT_DIR/OUTPUT_DIR, -P -s, stdin closed) ===")
    for sid, payload, expected in OFFICIAL_SAMPLES:
        with tempfile.TemporaryDirectory() as tmp:
            in_dir = os.path.join(tmp, "in")
            out_dir = os.path.join(tmp, "out")
            os.makedirs(in_dir)
            with open(os.path.join(in_dir, f"{sid}.in"), "wb") as f:
                f.write(payload)
            out_path = os.path.join(out_dir, f"{sid}.out")
            env = os.environ.copy()
            env["MAKEFUN_INPUT_DIR"] = in_dir
            env["MAKEFUN_OUTPUT_DIR"] = out_dir

            subprocess.run(
                [sys.executable, "-P", "-s", main_py],
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
            )
            with open(out_path, "rb") as f:
                got = f.read()
            assert got == expected, f"{sid}: got={got!r}, exp={expected!r}"

            ts = []
            for _ in range(15):
                os.remove(out_path)
                t0 = time.perf_counter()
                subprocess.run(
                    [sys.executable, "-P", "-s", main_py],
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=True,
                )
                ts.append((time.perf_counter() - t0) * 1000.0)
                with open(out_path, "rb") as f:
                    assert f.read() == expected
            ts.sort()
            print(f"  {sid}.in -> {sid}.out: {got.decode().strip():5s} | median={ts[len(ts)//2]:.2f} ms, min={ts[0]:.2f} ms")


def test_correctness() -> None:
    for n, expected in KNOWN_EMPTY_COUNTS.items():
        got = count_nqueens(n, [])
        assert got == expected, f"Empty N={n}: got {got}, expected {expected}"

    for n in range(1, 9):
        for r in range(n):
            for c in range(n):
                got = count_nqueens(n, [(r, c)])
                exp = naive_reference_count(n, [(r, c)])
                assert got == exp, f"Single-block N={n} ({r},{c}): got {got}, exp {exp}"

    rng = random.Random(20261219)
    for idx in range(1000):
        n = rng.randint(1, 10)
        all_cells = [(r, c) for r in range(n) for c in range(n)]
        mode = idx % 5
        if mode == 0:
            blocked = rng.sample(all_cells, rng.randint(0, max(1, (n * n) // 3)))
        elif mode == 1:
            blocked = rng.sample(all_cells, rng.randint(max(1, (n * n) // 2), n * n))
        elif mode == 2:
            bset = set()
            for _ in range(rng.randint(1, n * 2)):
                r, c = rng.randrange(n), rng.randrange(n)
                bset.add((r, c))
                bset.add((r, n - 1 - c))
            blocked = list(bset)
        elif mode == 3:
            bset = {(rng.randrange(n), c) for c in rng.sample(range(n), rng.randint(1, n))}
            rt = rng.randrange(n)
            bset |= {(rt, c) for c in rng.sample(range(n), rng.randint(1, n))}
            blocked = list(bset)
        else:
            blocked = rng.sample(all_cells, rng.randint(1, min(5, n * n)))

        got = count_nqueens(n, blocked)
        exp = naive_reference_count(n, blocked)
        assert got == exp, f"Random #{idx} N={n} blocked={blocked}: got {got}, exp {exp}"

    print("Correctness checks passed: N=1..12 empty, all single-blocks (N<=8), 1000 random blocked boards.")


def run_benchmark() -> None:
    main_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
    src = open(main_py, "r", encoding="utf-8").read()
    t0 = time.perf_counter()
    for _ in range(100):
        compile(src, "main.py", "exec")
    print(f"main.py size: {len(src.encode('utf-8'))} bytes | compile avg: {(time.perf_counter() - t0) * 1000 / 100:.2f} ms")

    reps_empty = 10000
    t0 = time.perf_counter()
    for _ in range(reps_empty):
        res_12 = count_nqueens(12, [])
    print(f"Empty N=12 (ans={res_12}, x{reps_empty}): Wall={(time.perf_counter() - t0) * 1e6 / reps_empty:.3f} us")

    rng = random.Random(998877)
    mixed: list[tuple[int, list[tuple[int, int]]]] = []
    for i in range(100):
        n = 12 if i < 60 else rng.randint(4, 11)
        all_cells = [(r, c) for r in range(n) for c in range(n)]
        kind = i % 5
        if kind == 0:
            blocked = []
        elif kind == 1:
            blocked = rng.sample(all_cells, rng.randint(1, n))
        elif kind == 2:
            blocked = rng.sample(all_cells, rng.randint(n, (n * n) // 3))
        elif kind == 3:
            bset = set()
            for _ in range(n):
                r, c = rng.randrange(n), rng.randrange(n)
                bset.add((r, c))
                bset.add((r, n - 1 - c))
            blocked = list(bset)
        else:
            rb = rng.randrange(n)
            blocked = [(rb, c) for c in range(n)]
        mixed.append((n, blocked))

    reps = 5
    t0 = time.process_time()
    w0 = time.perf_counter()
    total_sum = 0
    for _ in range(reps):
        cache: dict = {}
        total_sum = sum(count_nqueens(n, b, cache) for n, b in mixed)
    print(
        f"100 mixed N<=12 boards (x{reps}): CPU={(time.process_time()-t0)*1000/reps:.2f} ms, "
        f"Wall={(time.perf_counter()-w0)*1000/reps:.2f} ms (sum={total_sum})"
    )


if __name__ == "__main__":
    print(f"Python: {sys.version.split()[0]} | Machine: {platform.machine()} | Processor: {platform.processor()}")
    test_official_file_mode()
    test_correctness()
    run_benchmark()
