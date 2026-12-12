"""Replay the Unity 6.6 NUnit XML with the released Performance Benchmark Reporter 1.2.0."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory


XML = Path(__file__).parent / "results/managed-variant-6000.6/test.xml"


def double_gc_count(match):
    result = json.loads(match[1])
    group, = [g for g in result["SampleGroups"] if g["Name"] == "Time.GC()"]
    assert group["Samples"] == [1.0] * 5
    group["Samples"] = [2.0] * 5
    for field in ("Min", "Max", "Median", "Average", "StandardDeviation", "Sum"):
        group[field] *= 2
    return "##performancetestresult2:" + json.dumps(result, separators=(",", ":"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reporter", type=Path, help="path to UnityPerformanceBenchmarkReporter.dll")
    parser.add_argument("--dotnet", default="dotnet", help="dotnet host with the .NET Core 3.1 runtime")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        candidate = root / "changed.xml"
        # NUnit repeats the result at multiple suite levels. Keep every copy consistent.
        changed, count = re.subn(r"##performancetestresult2:([^\r\n]+)", double_gc_count,
                                 XML.read_text(encoding="utf-8-sig"))
        assert count > 0
        candidate.write_text(changed, encoding="utf-8")
        for name, source, code, expected in (("self", XML, 0, "1.00"), ("doubled", candidate, 1, "2.00")):
            report = root / name
            report.mkdir()
            result = subprocess.run([args.dotnet, str(args.reporter), f"--results={source}",
                                     f"--baseline={XML}", f"--report={report}", "--failonbaseline"],
                                    capture_output=True, text=True)
            assert result.returncode == code, (result.stdout, result.stderr)
            html, = report.rglob("*.html")
            page = html.read_text(encoding="utf-8-sig")

            def values(group):
                pattern = rf"ManagedVariantProbe_CheckedAllocation_{group}_Aggregated_Values = \['([^']+)', '([^']+)'\];"
                return re.search(pattern, page).groups()

            assert values("Time_GC__") == ("1.00", expected)
            time_values = values("Time")
            assert time_values[0] == time_values[1]
            print(f"{name}: exit={code}, Time.GC()={values('Time_GC__')}, Time={time_values}")


if __name__ == "__main__":
    main()
