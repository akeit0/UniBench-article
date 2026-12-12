"""Count boundary false positives for different choices of sampling unit on the saved A/A slots."""
from fractions import Fraction
from itertools import combinations
import json
from math import comb
from pathlib import Path
from statistics import median
from zipfile import ZipFile

from paired_gate import ARCHIVE, balanced_orders, required_above


def independent_threshold(n):
    # Upper tail <= 0.025 for independent fair signs at a two-sided 95% confidence level.
    return next(k for k in range(n + 1) if 40 * sum(comb(n, i) for i in range(k, n + 1)) <= 2**n)


def batches(archive, directory, index):
    path = f"{directory}/run.json.trials"
    trial = json.loads(archive.read(f"{path}/{index:08d}.json"))
    assert trial["exitCode"] == 0 and trial["error"] is None
    data = trial["data"]
    case, = json.loads(archive.read(f'{path}/{data["definition"]}.context'))["cases"]
    return [Fraction(b["ticks"], data["frequency"] * b["invocations"] * case["operationsPerInvocation"])
            for b in data["measured"]]


def main():
    limits = independent_threshold(120), independent_threshold(12), required_above(12)
    session_hits = []
    schedules = 0
    with ZipFile(ARCHIVE) as archive:
        headers = sorted(p for p in archive.namelist() if p.endswith("/baseline/run.json"))
        assert len(headers) == 16
        for header in headers:
            session = Path(header).parts[0]
            order = json.loads(archive.read(header))["pairing"]["order"]
            assert len(order) == 12 and order.count("A") == 6
            slots = []
            for index, first_arm in enumerate(order, 1):
                a, b = (batches(archive, f"{session}/{arm}", index) for arm in ("baseline", "candidate"))
                assert len(a) == len(b) == 10
                slots.append((a, b) if first_arm == "A" else (b, a))
            # At exactly +5%, B/A > 1.05 iff B's unscaled slot took longer than A's.
            # A whole launch (all ten batches) moves when its label is reassigned.
            signs = []
            for first, second in slots:
                signs.append([(sum(y > x for x, y in zip(a, b)), int(median(b) > median(a)))
                              for a, b in ((first, second), (second, first))])
            local = [0, 0, 0]
            for b_first in combinations(range(12), 6):
                counts = [pair[int(i in b_first)] for i, pair in enumerate(signs)]
                batch_count, pair_count = map(sum, zip(*counts))
                for j, (count, limit) in enumerate(zip((batch_count, pair_count, pair_count), limits)):
                    local[j] += count >= limit
                schedules += 1
            session_hits.append(local)
            # Cross-check the direct enumeration against the archive's existing counting method.
            expected, total = balanced_orders([pair[1][1] for pair in signs], [pair[0][1] for pair in signs], 12)
            assert local[2] == expected and total == comb(12, 6)
    assert schedules == 16 * comb(12, 6)
    for j, label in enumerate(("batch, independent", "launch pair, independent", "launch pair, balanced")):
        rates = [row[j] / comb(12, 6) for row in session_hits]
        hits = sum(row[j] for row in session_hits)
        print(f"{label}: threshold {limits[j]}, {hits}/{schedules} schedules ({hits/schedules:.2%}), "
              f"session range {min(rates):.2%} to {max(rates):.2%}")


if __name__ == "__main__":
    main()
