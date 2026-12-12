"""Collect the same-player crossover on a built Unity Player, then replay known tick shifts."""
import argparse
import hashlib
import json
import math
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from zipfile import ZipFile, ZIP_DEFLATED
from statistics import mean

from paired_gate import balanced_orders, launch_times

CASES = ("chunks.generate/v1", "probe/return-zero")
MODES = ("legacy", "short", "auto")
BUDGET = 110
SEEDS = (67001, 67002, 67003)
ARCHIVE = Path(__file__).parent / "results/windows-profile-budget/runs.zip"


def collect(cli, player, root):
    # Alternate workloads and rotate the mode order. Each cell has one shared
    # wall budget including any pilot. Compare one case at family size one.
    for r, seed in enumerate(SEEDS):
        for j in range(3):
            for c, case in enumerate(CASES):
                index = ((j + r) if c == 0 else (1 - j + r)) % 3
                mode = MODES[index]
                dest = root / f"r{r+1}" / mode / case.split("/")[0]
                if (dest / "session.json").exists():
                    continue
                dest.mkdir(parents=True, exist_ok=True)
                cmd = [cli, "compare", "--baseline-player", player, "--candidate-player", player,
                       "--case", case, "--seed", str(seed), "--ci", "--headless", "--format", "json",
                       "--budget", str(BUDGET), "--out", str(dest)]
                if mode != "legacy":
                    cmd += ["--" + mode]
                else:
                    cmd += ["--blocks", "12", "--target-ms", "10", "--warmup-batches", "8",
                            "--warmup-ms", "500", "--batches", "20"]
                if mode != "auto":
                    cmd.remove("--ci")
                    cmd += ["--quality", "warn"]  # Reproduce the original gate for the length-only control.
                start = time.monotonic()
                run = subprocess.run(cmd, capture_output=True, encoding="utf8", timeout=BUDGET + 30)
                wall = time.monotonic() - start
                if run.returncode not in (0, 2, 3):
                    raise RuntimeError(run.stderr)
                report = json.loads(run.stdout)
                row = dict(seconds=wall, exit=run.returncode, verdict=report["verdict"], budget=BUDGET,
                           reason=report.get("reason"), case=case, mode=mode, seed=seed)
                (dest / "session.json").write_text(json.dumps(row), encoding="utf8")
                print(r + 1, mode, case, round(wall, 1), row["verdict"], flush=True)


def matched_cost(cli, player, root):
    # Use the initial chunk wall times alone to fix the new count. A separate
    # full schedule for each experiment keeps the 15-pair gate replayable.
    case_dir = CASES[0].split("/")[0]
    def first_seconds(mode):
        return json.loads((root / "r1" / mode / case_dir / "session.json").read_bytes())["seconds"]
    count = max(1, round(12 * first_seconds("legacy") / first_seconds("short")))
    for r, seed in enumerate(SEEDS):
        for case in (CASES if r % 2 == 0 else reversed(CASES)):
            dest = root / f"r{r+1}" / "short-matched" / case.split("/")[0]
            if (dest / "session.json").exists():
                continue
            dest.mkdir(parents=True, exist_ok=True)
            cmd = [cli, "compare", "--baseline-player", player, "--candidate-player", player, "--case", case,
                   "--seed", str(seed), "--blocks", str(count), "--short", "--headless", "--quality", "warn",
                   "--format", "json", "--budget", str(BUDGET), "--out", dest]
            start = time.monotonic()
            run = subprocess.run(cmd, capture_output=True, encoding="utf8", timeout=BUDGET+30)
            assert run.returncode in (0, 2, 3), run.stderr
            row = dict(seconds=time.monotonic()-start, exit=run.returncode, verdict=json.loads(run.stdout)["verdict"],
                       budget=BUDGET, case=case, mode="short-matched", seed=seed, blocks=count)
            (dest / "session.json").write_text(json.dumps(row), encoding="utf8")
            print("matched", r + 1, case, count, round(row["seconds"], 1), row["verdict"], flush=True)


def examples(cli, player, root):
    # A new main run using the first chunk pilot, independent of its outcomes.
    # Count pilot cost separately for cold and recurring CI jobs.
    parent = root / "examples"
    parent.mkdir(exist_ok=True)
    pilot = next((root / "r1/auto/chunks.generate").rglob("pilot.json"), None)
    original = json.loads(pilot.read_bytes()) if pilot else None
    if original and original["recommendedBlocks"] and not (parent / "reuse/session.json").exists():
        pairs = [next((pilot.parent / "preliminary").glob(f"compare-*/{arm}/run.json"))
                 for arm in ("baseline", "candidate")]
        cmd = [cli, "pilot", *pairs, "--detect-percent", "7", "--format", "json", "--out", parent / "planning"]
        sizing = json.loads(subprocess.check_output(cmd, encoding="utf8"))
        dest = parent / "reuse"
        dest.mkdir(exist_ok=True)
        start = time.monotonic()
        run = subprocess.run([cli, "compare", "--plan", sizing["planPath"], "--baseline-player", player,
                              "--candidate-player", player, "--budget", str(BUDGET), "--ci", "--format", "json",
                              "--out", dest], capture_output=True, encoding="utf8", timeout=BUDGET+30)
        assert run.returncode in (0, 2, 3), run.stderr
        row = dict(seconds=time.monotonic()-start, pilotSeconds=original["pilotSeconds"],
                   verdict=json.loads(run.stdout)["verdict"], blocks=sizing["recommendedBlocks"])
        (dest / "session.json").write_text(json.dumps(row), encoding="utf8")
    for case in CASES:
        for mode in ("legacy", "short", "auto"):
            dest = parent / "run" / mode / case.split("/")[0]
            if (dest / "session.json").exists():
                continue
            dest.mkdir(parents=True, exist_ok=True)
            cmd = [cli, "run", "--player", player, "--case", case, "--headless", "--budget", str(BUDGET), "--out", dest]
            if mode == "legacy":
                cmd += ["--launches", "5", "--batches", "20", "--target-ms", "10", "--warmup-ms", "500", "--warmup-batches", "8"]
            elif mode == "short":
                cmd += ["--short"]
            start = time.monotonic()
            run = subprocess.run(cmd, capture_output=True, encoding="utf8", timeout=BUDGET+30)
            assert run.returncode in (0, 3), run.stderr
            row = dict(seconds=time.monotonic()-start, exit=run.returncode, mode=mode, case=case)
            (dest / "session.json").write_text(json.dumps(row), encoding="utf8")
            print("run", row, flush=True)


def io_root(path):
    # Some Windows hosts retain the Win32 limit on long paths. Pilot archives
    # legitimately have both GUID-named directories and SHA-256 context files.
    absolute = str(path.resolve())
    if os.name == "nt" and not absolute.startswith("\\\\?\\"):
        absolute = "\\\\?\\UNC\\" + absolute[2:] if absolute.startswith("\\\\") else "\\\\?\\" + absolute
    return Path(absolute)


def pack(root, output):
    root = io_root(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        pending = Path(temp) / "archive.zip"
        with ZipFile(pending, "w", ZIP_DEFLATED) as z:
            for f in sorted(root.rglob("*")):
                if f.is_file() and (f.name in ("session.json", "suite.json", "pilot.json", "experiment.json", "comparison.json", "preliminary-result.json", "run.json", "auto.json")
                                    or f.parent.name == "run.json.trials"):
                    name = "/".join(re.sub(r"^(compare|pilot|run)-[a-f0-9]{32}$", r"\1", part)
                                    for part in f.relative_to(root).parts)
                    z.write(f, name)
        with ZipFile(pending) as z:
            assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
        pending.replace(output)


def conditional_rates(src, percent):
    # Each observed chronological pair supplies both fixed slot times. Count every
    # balanced assignment of those slots with the same post-pilot profile and n.
    a, b = (src / arm / "run.json" for arm in ("baseline", "candidate"))
    order = json.loads(a.read_bytes())["pairing"]["order"]
    av, bv = launch_times(a, 0), launch_times(b, 0)
    sa, sb = launch_times(a, percent), launch_times(b, percent)
    boundary = 1.05 + 4 * math.ulp(1.05)
    first, second = [], []
    for arm, normal, swapped in zip(order, (x/y > boundary for x, y in zip(sb, av)),
                                    (x/y > boundary for x, y in zip(sa, bv)), strict=True):
        first.append(swapped if arm == "A" else normal)
        second.append(normal if arm == "A" else swapped)
    n = len(order)
    regressions, total = balanced_orders(first, second, n)
    within, _ = balanced_orders([not x for x in first], [not x for x in second], n)
    return regressions / total, (total - regressions - within) / total


def verify_collections(root):
    root = io_root(root)
    identities = set()
    seen = set()
    for path in root.glob("r*/*/*/session.json"):
        row = json.loads(path.read_bytes())
        assert row["seed"] in SEEDS and row["budget"] == BUDGET and row["case"] in CASES
        key = row["seed"], row["mode"], row["case"]
        assert key not in seen
        seen.add(key)
        for header in path.parent.rglob("run.json"):
            h = json.loads(header.read_bytes())
            assert h["caseId"] == row["case"] and h["headless"] and h["expectedGuid"]
            gate = h["pairing"]["gate"]
            assert gate["thresholdPercent"] == 5 and gate["confidence"] == .95 and gate["familySize"] == 1
            trials = header.with_suffix(".json.trials")
            for trial in trials.glob("*.json"):
                data = json.loads(trial.read_bytes())["data"]
                if data:
                    assert (trials / (data["definition"] + ".context")).is_file()
            for ctx in trials.glob("*.context"):
                content = ctx.read_bytes()
                assert hashlib.sha256(content).hexdigest() == ctx.stem
                build = json.loads(content)["player"]
                assert build["buildGuid"] == h["expectedGuid"].replace("-", "") or build["buildGuid"] == h["expectedGuid"]
                identities.add((build["buildGuid"], build["unity"], build["cpu"], build["backend"], build["scripts"]))
    assert seen == {(seed, mode, case) for seed in SEEDS for mode in (*MODES, "short-matched") for case in CASES}
    assert len(identities) == 1, identities
    print("Player identity", identities.pop())


def replay_shift(cli, src, pct):
    with tempfile.TemporaryDirectory() as temp:
        sides = []
        for arm in ("baseline", "candidate"):
            folder = Path(temp) / arm
            folder.mkdir()
            path = folder / "run.json"
            shutil.copy(src / arm / "run.json", path)
            shutil.copytree(src / arm / "run.json.trials", folder / "run.json.trials")
            sides.append(path)
        for f in sides[1].parent.glob("run.json.trials/*.json"):
            data = json.loads(f.read_bytes())
            for batch in data["data"]["measured"]:
                batch["ticks"] = (batch["ticks"] * (100 + pct) + 50) // 100
            f.write_text(json.dumps(data), encoding="utf8")
        command = [cli, "compare", *sides, "--format", "json"]
        def classify(ci):
            run = subprocess.run(command + (["--ci"] if ci else []), capture_output=True, encoding="utf8")
            assert run.returncode in (0, 2, 3), run.stderr
            verdict = json.loads(run.stdout)["verdict"]
            assert run.returncode == ({"regression": 2, "no-regression": 0, "improvement": 0, "inconclusive": 3}[verdict] if ci else 0)
            return verdict

        recorded = classify(False)
        actual_ci = classify(True)
        checked = json.loads(sides[0].read_bytes())["pairing"]["gate"].get("checkMeasurementQuality", False)
        assert actual_ci == (recorded if checked else "inconclusive")
        # Evaluate the release-candidate CI policy on identical observations.
        for path in sides:
            header = json.loads(path.read_bytes())
            header["pairing"]["gate"]["checkMeasurementQuality"] = True
            path.write_text(json.dumps(header), encoding="utf8")
        return recorded, classify(True)


def full_schedule(report):
    data = json.loads(report.read_bytes())
    return all(data[arm]["launches"]["planned"] == data[arm]["launches"]["attempted"]
               for arm in ("baseline", "candidate"))


def replay(cli, root):
    root = io_root(root)
    verify_collections(root)
    for case in CASES:
        for mode in (*MODES, "short-matched"):
            rows = []
            strict = []
            for session in sorted(root.glob(f"r*/{mode}/{case.split('/')[0]}/session.json")):
                meta = json.loads(session.read_bytes())
                row = [meta["seconds"]]
                checked = []
                reports = list(session.parent.rglob("comparison.json"))
                assert len(reports) <= 1
                if reports and not full_schedule(reports[0]):
                    print("Early stop:", case, mode, meta["seconds"], meta["verdict"],
                          "— remaining slots unobserved, omitted from counterfactual replay")
                    continue
                for pct in (0, 5, 6, 7, 10):
                    if not reports:
                        assert meta["verdict"] in ("insufficient", "inconclusive")
                        row.append((meta["verdict"], 0.0, 1.0))
                        checked.append(meta["verdict"])
                        continue
                    src = reports[0].parent
                    verdict, guarded = replay_shift(cli, src, pct)
                    if pct == 0:
                        assert verdict == meta["verdict"]
                    row.append((verdict, *conditional_rates(src, pct)))
                    checked.append(guarded)
                rows.append(row)
                strict.append(checked)
            print(case, mode, "wall seconds", [round(r[0], 1) for r in rows])
            for i, pct in enumerate((0, 5, 6, 7, 10), 1):
                if not rows:
                    continue
                values = [r[i][0] for r in rows]
                guarded = [v[i-1] for v in strict]
                print("quality required:", pct, guarded.count("regression"), "regressions,",
                      sum(v in ("insufficient", "inconclusive") for v in guarded), "undecided")
                print(pct, "regression", values.count("regression"), "undecided",
                      sum(v in ("insufficient", "inconclusive") for v in values), "of", len(values), "conditional regression/undecided",
                      f"{mean(r[i][1] for r in rows):.1%}/{mean(r[i][2] for r in rows):.1%}")

    for summary in sorted((root / "examples/run").glob("*/*/session.json")):
        meta = json.loads(summary.read_bytes())
        print("individual run", meta)
        for auto in summary.parent.rglob("auto.json"):
            report = json.loads(auto.read_bytes())
            print("  launches, verdict, median and interval:", report["mainLaunches"], report["verdict"],
                  report["median"], report["lower"], report["upper"])
    for report in (root / "examples/reuse").rglob("comparison.json"):
        print("reused plan", json.loads((root / "examples/reuse/session.json").read_bytes()))
        if not full_schedule(report):
            print("Early stop; remaining slots unobserved")
            continue
        print({pct: replay_shift(cli, report.parent, pct)[1] for pct in (0, 5, 6, 7, 10)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default="unibench")
    parser.add_argument("--examples", action="store_true", help="also measure individual runs and a reused pilot plan")
    parser.add_argument("--player", help="collect and archive a new experiment")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.player:
        if not args.root:
            parser.error("collection requires --root")
        collect(args.cli, args.player, args.root)
        matched_cost(args.cli, args.player, args.root)
        if args.examples:
            examples(args.cli, args.player, args.root)
        pack(args.root, args.archive)
        replay(args.cli, args.root)
    else:
        with tempfile.TemporaryDirectory() as temp:
            with ZipFile(args.archive) as z:
                z.extractall(temp)
            replay(args.cli, Path(temp))
