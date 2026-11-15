"""Compare the compiled C ABI with a separate execution of the existing Lean definitions."""

import argparse
from collections import Counter
import ctypes as ct
import json
from pathlib import Path
import random
import subprocess


U64_MAX = (1 << 64) - 1
SEED = 0x524832


class Mismatch(AssertionError):
    def __init__(self, case, label, actual, expected):
        self.case, self.label = case, label
        super().__init__(
            f"case {case['id']} {label} inputs={case['inputs']}: C={actual!r}, Lean={expected!r}"
        )


def equal(case, label, actual, expected):
    if actual != expected:
        raise Mismatch(case, label, actual, expected)


def make_cases():
    rng = random.Random(SEED)
    cases = []

    def add(operation, inputs):
        cases.append({"id": len(cases), "operation": operation, "inputs": list(inputs)})

    # Dense small inputs include 0/1, 2/3, all residues, and many perfect squares.
    special = [289, 361, 529, 561, 625, 729, 841, 1024, 1105, 1729, 2048, 4096, 9973, 10000]
    scalar = sorted(set(range(257)) | set(special) | {rng.randrange(257, 10001) for _ in range(48)})
    for n in scalar:
        add("scalar", [n])

    edges = [0, 1, 2, 3, 11, 12, 23, 24]
    edges += [base + offset for base in (1 << 31, 1 << 32, 1 << 63) for offset in (-1, 0, 1)]
    edges += list(range(U64_MAX - 47, U64_MAX + 1))
    for n in sorted(set(edges)):
        add("phase", [n])
    # Complete 24 x 24 residue comparison plus full-width arguments in both orders.
    for a in range(24):
        for b in range(24):
            add("difference", [a, b])
    for a in edges:
        add("difference", [a, U64_MAX])
        add("difference", [U64_MAX, a])

    batches = [[], [0], [2, 2, 0, 1, 3, 4, 12, 25], list(range(257)),
               list(reversed(special)), [rng.randrange(10001) for _ in range(64)]]
    for values in batches:
        add("batch", values)
        add("map", values)
    add("map", edges + list(reversed(edges)))

    intervals = [(0, 0), (0, 1), (0, 3), (2, 2), (3, 3), (4, 4), (1, 100),
                 (17, 100), (90, 110), (100, 90), (9970, 9990), (10000, 10000), (0, 256)]
    intervals += [(start, start + rng.randrange(65)) for start in (rng.randrange(400) for _ in range(16))]
    for start, stop in intervals:
        for capacity in (0, 1, 2, 512):
            add("search", [start, stop, capacity])
    # Full-width empty searches terminate without trial division at huge n.
    add("search", [U64_MAX, U64_MAX, 0])
    add("search", [U64_MAX, 0, 4])
    return cases


def load_reference(path, cases):
    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("schemaVersion") != "rh2.reference.v1":
        raise ValueError("unexpected Lean reference schema")
    rows = document.get("rows")
    if not isinstance(rows, list) or len(rows) != len(cases):
        raise ValueError("missing or extra Lean reference rows")
    for case, row in zip(cases, rows):
        if any(row.get(key) != case[key] for key in ("id", "operation", "inputs")):
            raise ValueError(f"Lean reference input/identity mismatch for case {case['id']}")
        values = row.get("values")
        if not isinstance(values, list) or any(type(n) is not int or not 0 <= n <= U64_MAX for n in values):
            raise ValueError(f"invalid Lean reference values for case {case['id']}")
    return rows


def reference(cases, artifacts, executable):
    artifacts.mkdir(parents=True, exist_ok=True)
    request = artifacts / "inputs.json"
    response = artifacts / "lean-reference.json"
    request.write_text(json.dumps(cases, separators=(",", ":")), encoding="utf-8")
    response.unlink(missing_ok=True)  # A failed run must not reuse an old oracle file.
    # CMake builds the independent oracle before CTest. CTest owns the timeout
    # and terminates the process tree, including the reference child.
    guard = subprocess.run(
        [str(executable.resolve()), "--check-native-guard"], capture_output=True, text=True,
    )
    if guard.returncode != 97:
        raise AssertionError(f"reference native-call guard failed (exit {guard.returncode})")
    print("PASS: reference native-call guard rejected the C ABI call", flush=True)
    print("Evaluating the compiled Lean reference...", flush=True)
    subprocess.run(
        [str(executable.resolve()), str(request), str(response)], check=True,
    )
    return load_reference(response, cases)


class Native:
    def __init__(self, library):
        self.lib = ct.CDLL(str(library.resolve()))
        u64, u8, size = ct.c_uint64, ct.c_uint8, ct.c_size_t
        signatures = {
            "get_interference_energy": ([u64], u64),
            "is_prime_phase": ([u64], u8),
            "get_phase": ([u64], u8),
            "get_phase_residue": ([u64], u64),
            "get_phase_difference": ([u64, u64], u64),
            "estimate_period": ([u64], u64),
            "get_interference_detail": ([u64, ct.POINTER(u8), ct.POINTER(u64), ct.POINTER(u64)], None),
            "get_interference_energy_batch": ([ct.POINTER(u64), ct.POINTER(u64), size], None),
            "map_to_phase": ([ct.POINTER(u64), ct.POINTER(u8), size], None),
            "search_stable_points": ([u64, u64, ct.POINTER(u64), ct.POINTER(size)], None),
        }
        for name, (arguments, result) in signatures.items():
            function = getattr(self.lib, name)
            function.argtypes, function.restype = arguments, result

    @staticmethod
    def guarded_buffer(element, count):
        marker = (1 << (8 * ct.sizeof(element))) - 1
        storage = (element * (count + 2))(*([marker] * (count + 2)))
        pointer = ct.cast(ct.byref(storage, ct.sizeof(element)), ct.POINTER(element))
        return storage, pointer, marker

    def check(self, row):
        c, xs, values = row, row["inputs"], row["values"]
        lib = self.lib
        operation = row["operation"]
        if operation in ("scalar", "phase"):
            n = xs[0]
            if operation == "scalar":
                energy, fast, stable, prime, phase8, phase64, residue, period, detail_residue = values
                equal(c, "get_interference_energy", lib.get_interference_energy(n), energy)
                equal(c, "get_interference_energy/Lean-fast", lib.get_interference_energy(n), fast)
                equal(c, "is_prime_phase/stable", lib.is_prime_phase(n), stable)
                equal(c, "is_prime_phase/Nat.Prime", lib.is_prime_phase(n), prime)
                p, e, r = ct.c_uint8(255), ct.c_uint64(U64_MAX), ct.c_uint64(U64_MAX)
                lib.get_interference_detail(n, ct.byref(p), ct.byref(e), ct.byref(r))
                equal(c, "get_interference_detail", [p.value, e.value, r.value], [phase8, energy, detail_residue])
            else:
                phase8, phase64, residue, period = values
            equal(c, "get_phase/u8", lib.get_phase(n), phase8)
            equal(c, "get_phase/u64", lib.get_phase(n), phase64)
            equal(c, "get_phase_residue", lib.get_phase_residue(n), residue)
            equal(c, "estimate_period", lib.estimate_period(n), period)
        elif operation == "difference":
            equal(c, "get_phase_difference", lib.get_phase_difference(*xs), values[0])
        elif operation in ("batch", "map"):
            inputs = (ct.c_uint64 * max(1, len(xs)))(*xs)
            element = ct.c_uint64 if operation == "batch" else ct.c_uint8
            output, pointer, marker = self.guarded_buffer(element, len(xs))
            function = lib.get_interference_energy_batch if operation == "batch" else lib.map_to_phase
            function(inputs, pointer, len(xs))
            equal(c, operation, list(output)[1:-1], values)
            equal(c, operation + "/bounds", [output[0], output[-1]], [marker, marker])
            equal(c, operation + "/input", list(inputs)[:len(xs)], xs)
        elif operation == "search":
            start, stop, capacity = xs
            output, pointer, marker = self.guarded_buffer(ct.c_uint64, capacity)
            count = ct.c_size_t(capacity)
            lib.search_stable_points(start, stop, pointer, ct.byref(count))
            equal(c, "search_stable_points/count", count.value, len(values))
            equal(c, "search_stable_points", list(output)[1:1 + count.value], values)
            equal(c, "search_stable_points/bounds", [output[0], output[-1]], [marker, marker])
            equal(c, "search_stable_points/unused", list(output)[1 + count.value:-1], [marker] * (capacity - count.value))
        else:
            raise ValueError(f"unhandled operation: {operation}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--negative-library", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    cases = make_cases()
    # The reference child runs before either C library is loaded. It never calls the C ABI.
    rows = reference(cases, args.artifacts.resolve(), args.reference)
    native = Native(args.library)
    for row in rows:
        native.check(row)
    print(f"PASS: {len(rows)} shared-input cases; seed={SEED}; families={dict(Counter(c['operation'] for c in cases))}")
    faulty = Native(args.negative_library)
    try:
        for row in rows:
            faulty.check(row)
    except Mismatch as mismatch:
        if mismatch.label != "get_interference_energy" or mismatch.case["inputs"] != [4]:
            raise
        print(f"PASS: negative control rejected: {mismatch}")
    else:
        raise AssertionError("negative control unexpectedly matched Lean")


if __name__ == "__main__":
    main()
