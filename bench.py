import platform
import random
import subprocess
import sys
import time

from main import count_nqueens, parse_cases, parse_input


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


def naive_reference_count(n: int, blocked: list[tuple[int, int]]) -> int:
    """Simple, unoptimized recursive reference solver for verifying correctness."""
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


def _norm_case_list(cases):
    return [(n, sorted(set(b))) for n, b in cases]


def test_correctness() -> None:
    # 1. Empty boards N = 1..12
    for n, expected in KNOWN_EMPTY_COUNTS.items():
        got = count_nqueens(n, [])
        assert got == expected, f"Empty N={n}: got {got}, expected {expected}"

    # 2. Tolerant single-case & multi-case stdin parser tests
    single_tests = [
        ("empty N=8", "8\n", [(8, [])]),
        ("N with K=0", "4\n0\n", [(4, [])]),
        ("N + r c (0-idx)", "4\n0 1\n2 3\n", [(4, [(0, 1), (2, 3)])]),
        ("N + K + r c", "4\n2\n0 1\n2 3\n", [(4, [(0, 1), (2, 3)])]),
        ("N K + r c", "4 2\n0 1\n2 3\n", [(4, [(0, 1), (2, 3)])]),
        ("N + r c (1-idx)", "4\n1 4\n4 2\n", [(4, [(0, 3), (3, 1)])]),
        ("punctuation coords", "4\n(0, 1)\n2,3\n", [(4, [(0, 1), (2, 3)])]),
        ("char grid", "4\n.#..\n....\n...x\n....\n", [(4, [(0, 1), (2, 3)])]),
        ("0/1 matrix", "4\n0 1 0 0\n0 0 0 0\n0 0 0 1\n0 0 0 0\n", [(4, [(0, 1), (2, 3)])]),
        ("single line N + pairs", "4 0 1 2 3\n", [(4, [(0, 1), (2, 3)])]),
        ("N=4 K=1 coord", "4\n1\n2 3\n", [(4, [(2, 3)])]),
        ("N=4 K=0 inline", "4 0\n", [(4, [])]),
        ("whitespace only", "   \n", []),
    ]
    for label, text, exp in single_tests:
        got = parse_cases(text)
        assert _norm_case_list(got) == _norm_case_list(exp), f"Parser {label}: got={got}, exp={exp}"
    assert parse_input("4\n0 1\n2 3\n")[0] == 4

    multi_tests = [
        ("blank-line multi", "4\n0 1\n\n8\n", [(4, [(0, 1)]), (8, [])]),
        ("T + N K + pairs", "2\n4 0\n4 1\n0 1\n", [(4, []), (4, [(0, 1)])]),
        ("T + N / K / pairs", "2\n4\n1\n0 1\n8\n0\n", [(4, [(0, 1)]), (8, [])]),
        ("T + empty Ns", "3\n4\n8\n12\n", [(4, []), (8, []), (12, [])]),
        (
            "T + grids",
            "2\n4\n.#..\n....\n....\n....\n4\n....\n....\n....\n....\n",
            [(4, [(0, 1)]), (4, [])],
        ),
        ("stream N K no T", "4 0\n4 1\n0 1\n", [(4, []), (4, [(0, 1)])]),
        (
            "T + N K (1-idx)",
            "2\n4 2\n1 4\n4 2\n4 0\n",
            [(4, [(0, 3), (3, 1)]), (4, [])],
        ),
    ]
    for label, text, exp in multi_tests:
        got = parse_cases(text)
        assert _norm_case_list(got) == _norm_case_list(exp), f"Multi parser {label}: got={got}, exp={exp}"

    # 3. Exhaustive single-cell blocked for N=1..8
    rng = random.Random(20261219)
    for n in range(1, 9):
        for r in range(n):
            for c in range(n):
                got = count_nqueens(n, [(r, c)])
                exp = naive_reference_count(n, [(r, c)])
                assert got == exp, f"Single-block N={n} ({r},{c}): got {got}, exp {exp}"

    # 4. 1000 random blocked boards (including sparse, dense, impossible, symmetric, forced chains)
    for idx in range(1000):
        n = rng.randint(1, 10)
        all_cells = [(r, c) for r in range(n) for c in range(n)]
        mode = idx % 5
        if mode == 0:
            k = rng.randint(0, max(1, (n * n) // 3))
            blocked = rng.sample(all_cells, k)
        elif mode == 1:
            k = rng.randint(max(1, (n * n) // 2), n * n)
            blocked = rng.sample(all_cells, k)
        elif mode == 2:
            blocked_set = set()
            for _ in range(rng.randint(1, n * 2)):
                r = rng.randrange(n)
                c = rng.randrange(n)
                blocked_set.add((r, c))
                blocked_set.add((r, n - 1 - c))
            blocked = list(blocked_set)
        elif mode == 3:
            blocked_set = set()
            for c in rng.sample(range(n), rng.randint(1, n)):
                blocked_set.add((rng.randrange(n), c))
            r_target = rng.randrange(n)
            for c in rng.sample(range(n), rng.randint(1, n)):
                blocked_set.add((r_target, c))
            blocked = list(blocked_set)
        else:
            # Sparse K=1..5 (specifically exercises inclusion-exclusion on N=10)
            k = rng.randint(1, min(5, n * n))
            blocked = rng.sample(all_cells, k)

        got = count_nqueens(n, blocked)
        exp = naive_reference_count(n, blocked)
        assert got == exp, f"Random #{idx} N={n} blocked={blocked}: got {got}, exp {exp}"

    print(
        f"Correctness checks passed: N=1..12 empty counts, {len(single_tests)} single-case + "
        f"{len(multi_tests)} multi-case parser tests, all single-blocks (N<=8), 1000 random blocked boards."
    )


def run_benchmark() -> None:
    rng = random.Random(998877)
    all12 = [(r, c) for r in range(12) for c in range(12)]

    # 1. Empty board N=1..12 lookup timing (in-process)
    reps_empty = 10000
    t0 = time.process_time()
    w0 = time.perf_counter()
    res_12 = 0
    for _ in range(reps_empty):
        res_12 = count_nqueens(12, [])
    cpu_us = (time.process_time() - t0) * 1e6 / reps_empty
    wall_us = (time.perf_counter() - w0) * 1e6 / reps_empty
    print(f"Empty N=12 (ans={res_12}, x{reps_empty}): CPU={cpu_us:.3f} us, Wall={wall_us:.3f} us")

    reps_all = 2000
    t0 = time.perf_counter()
    for _ in range(reps_all):
        for n in range(1, 13):
            count_nqueens(n, [])
    wall_us = (time.perf_counter() - t0) * 1e6 / reps_all
    print(f"Empty N=1..12 suite (x{reps_all}): Wall={wall_us:.3f} us")

    # 2. Specific N=12 blocked cases (sparse IE, medium, heavy, symmetric, unsolvable, forced)
    cases = {
        "k1_12": (12, [(1, 2)]),
        "k2_12": (12, [(1, 2), (5, 7)]),
        "k3_12": (12, [(0, 1), (3, 7), (9, 4)]),
        "k4_12": (12, [(0, 1), (3, 7), (9, 4), (6, 10)]),
        "k5_12": (12, [(0, 1), (3, 7), (9, 4), (6, 10), (11, 2)]),
        "k6_12": (12, [(0, 1), (3, 7), (9, 4), (6, 10), (11, 2), (4, 0)]),
        "k12_12": (12, rng.sample(all12, 12)),
        "k24_12": (12, rng.sample(all12, 24)),
        "k36_12": (12, rng.sample(all12, 36)),
        "k48_12": (12, rng.sample(all12, 48)),
        "sym_12": (
            12,
            list(
                {(r, c) for r, c in rng.sample(all12, 6)}
                | {(r, 11 - c) for r, c in rng.sample(all12, 6)}
            ),
        ),
        "unsolv_row_12": (12, [(5, c) for c in range(12)]),
        "forced_chain_12": (12, [(r, c) for r in range(5) for c in range(12) if c != (r * 2) % 12]),
    }
    for name, (n, blk) in cases.items():
        reps = 5
        t0 = time.perf_counter()
        ans = 0
        for _ in range(reps):
            ans = count_nqueens(n, blk)
        dt = (time.perf_counter() - t0) * 1000.0 / reps
        print(f"  {name:16s}: ans={ans:5d}, avg={dt:7.3f} ms")

    # 3. 100 mixed N<=12 suite (same seed & layout as original bench.py)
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
            r_block = rng.randrange(n)
            blocked = [(r_block, c) for c in range(n)]
        mixed.append((n, blocked))

    reps_suite = 5
    t0 = time.process_time()
    w0 = time.perf_counter()
    total_sum = 0
    for _ in range(reps_suite):
        cache: dict = {}
        total_sum = sum(count_nqueens(n, b, cache) for n, b in mixed)
    cpu_ms = (time.process_time() - t0) * 1000.0 / reps_suite
    wall_ms = (time.perf_counter() - w0) * 1000.0 / reps_suite
    print(
        f"100 mixed N<=12 boards (60% N=12, x{reps_suite}): "
        f"CPU={cpu_ms:.3f} ms, Wall={wall_ms:.3f} ms (avg {wall_ms/100:.3f} ms/board, sum={total_sum})"
    )

    # 4. Cold-start subprocess timing (includes Python interpreter startup)
    print("\n=== Cold-start subprocess (includes Python startup) ===")
    for label, inp in [
        ("empty N=12", "12\n"),
        ("empty N=8", "8\n"),
        ("k2 N=12", "12\n1 2\n5 7\n"),
        ("multi 3 empty", "3\n4\n8\n12\n"),
    ]:
        subprocess.run([sys.executable, "main.py"], input=inp, text=True, capture_output=True, check=True)
        ts = []
        out = ""
        for _ in range(15):
            t0 = time.perf_counter()
            res = subprocess.run([sys.executable, "main.py"], input=inp, text=True, capture_output=True, check=True)
            ts.append((time.perf_counter() - t0) * 1000.0)
            out = res.stdout.strip().replace("\n", ",")
        ts.sort()
        print(f"  {label:16s}: ans={out}, median={ts[len(ts)//2]:.2f} ms, min={ts[0]:.2f} ms")


if __name__ == "__main__":
    print(f"Python: {sys.version.split()[0]} | Machine: {platform.machine()} | Processor: {platform.processor()}")
    test_correctness()
    run_benchmark()
