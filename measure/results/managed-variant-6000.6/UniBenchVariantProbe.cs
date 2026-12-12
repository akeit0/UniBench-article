#if UNIBENCH
using UniBench;

public static class UniBenchVariantProbe
{
    static byte[] retained;
    [BenchmarkRegistration]
    internal static void Configure(BenchmarkSuite suite)
    {
        suite.Case("variant/checked-allocation").Measure(Run);
    }

    static int Run()
    {
#if UNITY_ENABLE_CHECKS
        retained = new byte[64];
        return retained.Length;
#else
        return 0;
#endif
    }
}
#endif