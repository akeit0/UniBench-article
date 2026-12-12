"""Reanalyze the archived Windows A/A sessions and the iPhone launch pairs."""

import argparse
from collections import Counter
from functools import cache
import json
import math
from pathlib import Path
from statistics import median
import subprocess
import tempfile
from zipfile import ZipFile


EFFECTS = (0, 5, 6, 7, 10)
SIZES = range(7, 13)
ARCHIVE = Path(__file__).parent / "results/windows-chunks-aa/runs.zip"


@cache
def required_above(n):
    """Check every possible number of B-first-favorable slots at the sharp null."""
    weights = {n // 2, (n + 1) // 2}
    orders = sum(math.comb(n, w) for w in weights)
    worst = [0] * (n + 1)
    for favorable in range(n + 1):
        counts = [0] * (n + 1)
        for w in weights:
            for j in range(max(0, favorable + w - n), min(favorable, w) + 1):
                misses = favorable + w - 2 * j
                counts[misses] += math.comb(favorable, j) * math.comb(n - favorable, w - j)
        tail = 0
        for misses, count in enumerate(counts):
            tail += count
            worst[misses] = max(worst[misses], tail)
    return next((k for k in range(1, n + 1) if 40 * worst[n - k] <= orders), n + 1)


def launch_times(run, percent, *, write_ticks=False):
    trials = run.parent / "run.json.trials"
    times = []
    for path in sorted(trials.glob("*.json")):
        trial = json.loads(path.read_bytes())
        assert trial["exitCode"] == 0 and trial["error"] is None
        data = trial["data"]
        case, = json.loads((trials / (data["definition"] + ".context")).read_bytes())["cases"]
        values = []
        for batch in data["measured"]:
            # Integer clock ticks rounded to nearest, keeping the calibrated work fixed.
            ticks = (batch["ticks"] * (100 + percent) + 50) // 100
            values.append(ticks * 1e9 / data["frequency"] / batch["invocations"] / case["operationsPerInvocation"])
            if write_ticks:
                batch["ticks"] = ticks
        times.append(median(values))
        if write_ticks and percent:
            path.write_text(json.dumps(trial), encoding="utf-8")
    return times


def balanced_orders(first, second, n):
    """Count all balanced AB/BA assignments giving a regression on these n pairs.

    first[i] and second[i] say whether putting B first or second, respectively,
    takes pair i above the practical threshold after injecting the effect.
    """
    needed = required_above(n)
    # The key counts B-first assignments and pairs above the threshold. Grouping
    # partial schedules by these counts makes the 48-pair calculation tractable.
    paths = {(0, 0): 1}
    for i in range(n):
        following = Counter()
        for (b_first, above), count in paths.items():
            following[b_first + 1, above + first[i]] += count
            following[b_first, above + second[i]] += count
        paths = following
    wins, orders = 0, 0
    for (b_first, above), count in paths.items():
        if abs(n - 2 * b_first) <= 1:
            orders += count
            if above >= needed:
                wins += count
    assert orders == math.comb(n, n // 2) * (1 + n % 2)
    return wins, orders


def cli_replay(cli, baseline, candidate):
    result = subprocess.run([cli, "compare", baseline, candidate, "--format", "json"],
                            capture_output=True, encoding="utf-8")
    if result.returncode not in (0, 2, 3):
        raise RuntimeError(result.stderr or result.stdout)
    report = json.loads(result.stdout)
    assert result.returncode == 0  # Historical diagnostic gate; current CI requires quality-checked evidence.
    return report


def iphone_reanalysis():
    # The earlier iPhone archive stores the same batch measurements inline in run.json.
    for folder in ("iphone14-thermal-aa", "iphone14-sum-case-pair"):
        times = {}
        for arm in ("baseline", "candidate"):
            run = json.loads((ARCHIVE.parent.parent / folder / arm / "run.json").read_bytes())
            times[arm] = []
            for trial in run["trials"]:
                assert trial["exitCode"] == 0 and trial["error"] is None
                data = trial["data"]
                case, = data["cases"]
                times[arm].append(median(batch["ticks"] / data["frequency"] / batch["invocations"]
                                         / case["operationsPerInvocation"] for batch in data["measured"]))
        ratios = sorted(b / a for a, b in zip(times["baseline"], times["candidate"], strict=True))
        needed = required_above(len(ratios))
        center = math.exp(median(math.log(r) for r in ratios))
        print(f"{folder}: ratio {center:.6f}, interval [{ratios[-needed]:.6f}, {ratios[needed-1]:.6f}]")
        if folder == "iphone14-thermal-aa":
            a, b = times["baseline"], times["candidate"]
            half = len(a) // 2
            print(f"  early A, late B: {median(b[half:]) / median(a[:half]):.6f}")
            print(f"  late A, early B: {median(b[:half]) / median(a[half:]):.6f}")
            for percent in (6, 7, 10):
                hits = sum(r / center * (1 + percent/100) > 1.05 + 4 * math.ulp(1.05) for r in ratios)
                p = (hits + 1) / (len(ratios) + 2)
                for n in range(1, 1001):
                    power = sum(math.comb(n, k) * p**k * (1-p)**(n-k) for k in range(required_above(n), n+1))
                    if power >= .8:
                        print(f"  +{percent}%: {hits} pilot hits, {n} pairs, modeled power {power:.1%}")
                        break


def classify(lower, upper, boundary):
    if lower > boundary:
        return "regression"
    speedup = 1 / 1.05
    if upper < speedup - 4 * math.ulp(speedup):
        return "improvement"
    return "no-regression" if upper <= boundary else "inconclusive"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", help="also replay all full 12-pair sessions with this UniBench executable")
    args = parser.parse_args()
    iphone_reanalysis()
    # The CLI allows four binary64 ULPs at the practical boundary for clock conversions.
    boundary = 1.05 + 4 * math.ulp(1.05)
    print("injected % | 12-pair regressions / 16 | fraction of balanced orders at n=7..12, 24, 48")
    with ZipFile(ARCHIVE) as archive:
        for percent in EFFECTS:
            detected_count = 0
            wins, orders = Counter(), Counter()
            observed = Counter()
            all_first, all_second = [], []
            with tempfile.TemporaryDirectory() as tmp:
                # Each effect starts from the original ticks. The archive stays untouched.
                archive.extractall(tmp)
                for session in range(1, 17):
                    root = Path(tmp) / f"session-{session:02}"
                    baseline, candidate = [root / arm / "run.json" for arm in ("baseline", "candidate")]
                    original = json.loads((root / "comparison.json").read_bytes())
                    assert original["gate"] == dict(thresholdPercent=5, confidence=.95, familySize=1, allowChange="")
                    assert original["baseline"]["conditions"] == original["candidate"]["conditions"]
                    plan = json.loads(baseline.read_bytes())["pairing"]
                    assert plan["seed"] == 6800 + session and plan["experiment"] == original["experiment"]
                    a, b = launch_times(baseline, 0), launch_times(candidate, 0)
                    assert len(a) == len(b) == 12
                    scaled_a = launch_times(baseline, percent)
                    scaled_b = launch_times(candidate, percent, write_ticks=bool(args.cli))
                    rows = original["timeline"]["blocks"]
                    assert [row["order"][0] for row in rows] == list(plan["order"])
                    assert plan["order"].count("A") == plan["order"].count("B") == 6
                    first, second = [], []
                    ratios = [y / x for x, y in zip(a, scaled_b)]
                    actual = [ratio > boundary for ratio in ratios]
                    for i, row in enumerate(rows):
                        swapped = scaled_a[i] / b[i] > boundary
                        assert row["order"] in ("AB", "BA")
                        if row["order"] == "AB":
                            first.append(swapped)
                            second.append(actual[i])
                        else:
                            first.append(actual[i])
                            second.append(swapped)
                    ordered = sorted(ratios)
                    needed = required_above(len(ordered))
                    lower, upper = ordered[-needed], ordered[needed - 1]
                    verdict = classify(lower, upper, boundary)
                    detected = verdict == "regression"
                    detected_count += detected
                    for n in SIZES:
                        w, total = balanced_orders(first, second, n)
                        wins[n] += w
                        orders[n] += total
                    all_first.extend(first)
                    all_second.extend(second)
                    if not percent:
                        for x, y, row in zip(a, b, rows, strict=True):
                            assert math.isclose(x, row["baseline"], rel_tol=1e-12)
                            assert math.isclose(y, row["candidate"], rel_tol=1e-12)
                        observed[verdict] += 1
                    if args.cli:
                        replay = cli_replay(args.cli, baseline, candidate)
                        assert verdict == replay["verdict"], (session, percent, verdict, replay["verdict"])
                        assert replay["interval"]["method"] == "balanced-order-sign"
                        assert math.isclose(replay["interval"]["lower"], lower, rel_tol=1e-12)
                        assert math.isclose(replay["interval"]["upper"], upper, rel_tol=1e-12)
                        effect = math.exp(median(math.log(ratio) for ratio in ratios))
                        assert math.isclose(effect, replay["effectRatio"], rel_tol=1e-12)
            for n in (24, 48):
                # Consecutive, disjoint windows; one balanced schedule per window.
                for i in range(0, len(all_first), n):
                    w, total = balanced_orders(all_first[i:i+n], all_second[i:i+n], n)
                    wins[n] += w
                    orders[n] += total
            rates = " ".join(f"{wins[n]}/{orders[n]} ({wins[n]/orders[n]:.1%})" for n in (*SIZES, 24, 48))
            print(f"{percent:>10} | {detected_count:>2}/16 | {rates}")
            if observed:
                print("full A/A verdicts:", dict(observed))


if __name__ == "__main__":
    main()
