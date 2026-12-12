"""Replay the saved Windows comparisons and two controlled changes to the candidate batches."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import ZipFile


def verify(cli, root):
    def command(*args, code):
        result = subprocess.run([cli, *args], capture_output=True, encoding="utf8")
        assert result.returncode == code, (result.stdout, result.stderr)
        return result

    def compare(folder, code):
        result = command("compare", folder / "baseline/run.json", folder / "candidate/run.json",
                         "--ci", "--format", "json", code=code)
        row = json.loads(result.stdout)
        print(row["verdict"], row["pairChanges"]["count"], row["effectRatio"], row["interval"], row["reason"])
        return row

    for name, code in (("control", 0), ("tiny", 3), ("boundary", 3)):
        folder = root / name / "compare"
        saved = json.loads((folder / "comparison.json").read_bytes())
        replay = compare(folder, code)
        for field in ("verdict", "reason", "gate", "effectRatio", "pairChanges", "interval"):
            assert replay[field] == saved[field]

    for name, factor, first_half, code in (("uniform", 1.07, False, 2), ("shift", 1.20, True, 3)):
        folder = Path(shutil.copytree(root / "control/compare", root / name))
        for trial in (folder / "candidate/run.json.trials").glob("*.json"):
            record = json.loads(trial.read_bytes())
            batches = record["data"]["measured"]
            for batch in batches[:len(batches)//2] if first_half else batches:
                batch["ticks"] = round(batch["ticks"] * factor)
            trial.write_text(json.dumps(record), encoding="utf8")
        row = compare(folder, code)
        assert row["verdict"] == ("inconclusive" if first_half else "regression")
        assert row["interval"]["lower"] > 1.05

    preliminary = root / "auto/run/preliminary/run.json"
    for fmt in ("text", "md"):
        assert "preliminary" in command("report", preliminary, "--format", fmt, code=0).stdout.lower()
    for fmt in ("github", "unity"):
        result = command("report", preliminary, "--format", fmt, code=1)
        assert not result.stdout.strip() and "preliminary" in result.stderr
        result = command("report", preliminary, root / "control/compare/baseline/run.json", "--format", fmt, code=0)
        report = json.loads(result.stdout)
        names = [row["name"] for row in report] if fmt == "github" else [row["Name"] for row in report["Results"]]
        assert all("return-zero" not in name for name in names) and "chunks.generate/v1" in names
        mixed = command("report", root / "auto/run/auto.json", root / "control/compare/baseline/run.json", "--format", fmt, code=0)
        assert json.loads(mixed.stdout) == report and "preliminary-only" in mixed.stderr
    floor = json.loads((root / "floor/session.json").read_bytes())
    assert floor["measuredLaunches"] == 0 and floor["exitCode"] == 3


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default="unibench")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        with ZipFile(Path(__file__).parent / "results/windows-quality-stop/runs.zip") as archive:
            archive.extractall(temp)
        verify(args.cli, Path(temp))
