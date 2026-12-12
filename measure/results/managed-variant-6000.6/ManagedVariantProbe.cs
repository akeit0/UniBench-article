using System;
using System.Diagnostics;
using System.Reflection;
using NUnit.Framework;
using Unity.PerformanceTesting;
using UnityEngine;

public class ManagedVariantProbe
{
    static byte[] retained;
    [Test, Performance]
    public void CheckedAllocation()
    {
        var flags = "";
#if UNITY_INCLUDE_INSTRUMENTATION
        flags += " instrumentation";
#endif
#if UNITY_ENABLE_CHECKS
        flags += " checks";
#endif
#if UNITY_ASSERTIONS
        flags += " assertions";
#endif
#if ENABLE_PROFILER
        flags += " profiler";
#endif
        var attr = typeof(ManagedVariantProbe).Assembly.GetCustomAttribute<DebuggableAttribute>();
        UnityEngine.Debug.Log($"VariantProbe unity={Application.unityVersion} platform={Application.platform} development={UnityEngine.Debug.isDebugBuild} disableOptimizations={attr?.IsJITOptimizerDisabled == true} flags={flags.Trim()}");
        Measure.Method(() =>
        {
#if UNITY_ENABLE_CHECKS
            retained = new byte[64];
#endif
        }).WarmupCount(3).MeasurementCount(5).IterationsPerMeasurement(64).GC().Run();
    }
}
