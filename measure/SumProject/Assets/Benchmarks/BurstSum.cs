#if UNITY_6000_6_OR_NEWER
using UniBench;
using Unity.Burst;
using Unity.Collections;

[BurstCompile]
public static class BurstSum
{
    private const int Count = 1024;

    [BenchmarkRegistration]
    internal static void Configure(BenchmarkSuite suite) =>
        suite.Case("burst.sum/1024", operationsPerInvoke: Count, unit: "element")
            .Setup(CreateInput)
            .Teardown(values => values.Dispose())
            .Measure(values => Sum(in values))
            .Expect(Count * (Count - 1) / 2);

    private static NativeArray<int> CreateInput()
    {
        var values = new NativeArray<int>(Count, Allocator.Persistent);
        for (int i = 0; i < values.Length; i++) values[i] = i;
        return values;
    }

    [BurstCompile(CompileSynchronously = true)]
    public static int Sum(in NativeArray<int> values)
    {
        int sum = 0;
        for (int i = 0; i < values.Length; i++) sum += values[i];
        MarkManagedFallback(ref sum);
        return sum;
    }

    // A successful Expect also checks that the Editor executed the Burst entry point.
    [BurstDiscard]
    private static void MarkManagedFallback(ref int sum) => sum = -1;
}
#endif
