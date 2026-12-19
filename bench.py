import platform
import random
import sys
import time

from main import count_nqueens, parse_input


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


def test_correctness() -> None:
    # 1. Empty boards N = 1..12
    for n, expected in KNOWN_EMPTY_COUNTS.items():
        got = count_nqueens(n, [])
        assert got == expected, f"Empty N={n}: got {got}, expected {expected}"

    # 2. Tolerant stdin parser tests
    assert parse_input("8\n") == (8, [])
    assert parse_input("4\n0\n") == (4, [])
    assert parse_input("4\n0 1\n2 3\n") == (4, [(0, 1), (2, 3)]) or set(parse_input("4\n0 1\n2 3\n")[1]) == {(0, 1), (2, 3)}
    n_p, b_p = parse_input("4\n2\n0 1\n2 3\n")
    assert n_p == 4 and set(b_p) == {(0, 1), (2, 3)}
    n_p, b_p = parse_input("4 2\n0 1\n2 3\n")
    assert n_p == 4 and set(b_p) == {(0, 1), (2, 3)}
    n_p, b_p = parse_input("4\n1 4\n4 2\n")
    assert n_p == 4 and set(b_p) == {(0, 3), (3, 1)}
    n_p, b_p = parse_input("4\n(0, 1)\n2,3\n")
    assert n_p == 4 and set(b_p) == {(0, 1), (2, 3)}
    n_p, b_p = parse_input("4\n.#..\n....\n...x\n....\n")
    assert n_p == 4 and set(b_p) == {(0, 1), (2, 3)}
    n_p, b_p = parse_input("4\n0 1 0 0\n0 0 0 0\n0 0 0 1\n0 0 0 0\n")
    assert n_p == 4 and set(b_p) == {(0, 1), (2, 3)}

    # 3. Exhaustive / randomized blocked-board verification against naive reference
    rng = random.Random(20261219)
    # All single-cell blocked for N=1..8
    for n in range(1, 9):
        for r in range(n):
            for c in range(n):
                got = count_nqueens(n, [(r, c)])
                exp = naive_reference_count(n, [(r, c)])
                assert got == exp, f"Single-block N={n} ({r},{c}): got {got}, exp {exp}"

    # 1000 random blocked boards (including symmetric, dense, impossible, transposed-heavy)
    for idx in range(1000):
        n = rng.randint(1, 10)
        all_cells = [(r, c) for r in range(n) for c in range(n)]
        mode = idx % 4
        if mode == 0:
            # Sparse/medium random blocks
            k = rng.randint(0, max(1, (n * n) // 3))
            blocked = rng.sample(all_cells, k)
        elif mode == 1:
            # Heavy / unsolvable blocks
            k = rng.randint(max(1, (n * n) // 2), n * n)
            blocked = rng.sample(all_cells, k)
        elif mode == 2:
            # Horizontally symmetric blocks (tests symmetry branch with blocks)
            blocked_set = set()
            for _ in range(rng.randint(1, n * 2)):
                r = rng.randrange(n)
                c = rng.randrange(n)
                blocked_set.add((r, c))
                blocked_set.add((r, n - 1 - c))
            blocked = list(blocked_set)
        else:
            # Heavy single-row / single-col blocks (tests MRV + transpose branches)
            blocked_set = set()
            for c in rng.sample(range(n), rng.randint(1, n)):
                blocked_set.add((rng.randrange(n), c))
            r_target = rng.randrange(n)
            for c in rng.sample(range(n), rng.randint(1, n)):
                blocked_set.add((r_target, c))
            blocked = list(blocked_set)

        got = count_nqueens(n, blocked)
        exp = naive_reference_count(n, blocked)
        assert got == exp, f"Random #{idx} N={n} blocked={blocked}: got {got}, exp {exp}"

    print("Correctness checks passed: N=1..12 empty counts, parser formats, all single-blocks (N<=8), 1000 random blocked boards.")


def run_benchmark() -> None:
    # 1. Empty board N=12 repeated timing
    reps_empty = 50
    t0 = time.process_time()
    w0 = time.perf_counter()
    res_12 = 0
    for _ in range(reps_empty):
        res_12 = count_nqueens(12, [])
    cpu_ms = (time.process_time() - t0) * 1000.0 / reps_empty
    wall_ms = (time.perf_counter() - w0) * 1000.0 / reps_empty
    print(f"Empty N=12 (ans={res_12}, x{reps_empty}): CPU={cpu_ms:.3f} ms, Wall={wall_ms:.3f} ms")

    # 2. Empty board N=1..12 total
    reps_all = 20
    t0 = time.process_time()
    w0 = time.perf_counter()
    for _ in range(reps_all):
        for n in range(1, 13):
            count_nqueens(n, [])
    cpu_ms = (time.process_time() - t0) * 1000.0 / reps_all
    wall_ms = (time.perf_counter() - w0) * 1000.0 / reps_all
    print(f"Empty N=1..12 suite (x{reps_all}): CPU={cpu_ms:.3f} ms, Wall={wall_ms:.3f} ms")

    # 3. Stress suite of 100 mixed N=1..12 blocked boards (sparse, symmetric, dense, unsolvable)
    rng = random.Random(998877)
    cases: list[tuple[int, list[tuple[int, int]]]] = []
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
            # Make an unsolvable / near-full-row case
            r_block = rng.randrange(n)
            blocked = [(r_block, c) for c in range(n)]
        cases.append((n, blocked))

    reps_suite = 5
    t0 = time.process_time()
    w0 = time.perf_counter()
    total_sum = 0
    for _ in range(reps_suite):
        total_sum = sum(count_nqueens(n, b) for n, b in cases)
    cpu_ms = (time.process_time() - t0) * 1000.0 / reps_suite
    wall_ms = (time.perf_counter() - w0) * 1000.0 / reps_suite
    print(f"100 mixed N<=12 boards (60% N=12, x{reps_suite}): CPU={cpu_ms:.3f} ms, Wall={wall_ms:.3f} ms (avg {wall_ms/100:.3f} ms/board, sum={total_sum})")


if __name__ == "__main__":
    print(f"Python: {sys.version.split()[0]} | Machine: {platform.machine()} | Processor: {platform.processor()}")
    test_correctness()
    run_benchmark()
