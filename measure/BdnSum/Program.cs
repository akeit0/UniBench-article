using BenchmarkDotNet.Attributes;
using BenchmarkDotNet.Running;
using SumBench;

BenchmarkRunner.Run<SumBenchmarks>(args: args);

[MemoryDiagnoser]
public class SumBenchmarks
{
    [Params(1_000, 100_000)] public int Length;
    private int[] values;

    [GlobalSetup] public void Setup() => values = SumCode.CreateValues(Length);

    [Benchmark(Baseline = true)] public long ForLoop() => SumCode.ForLoop(values);
    [Benchmark] public long Foreach() => SumCode.Foreach(values);
    [Benchmark] public long Linq() => SumCode.Linq(values);
}
