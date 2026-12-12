using NUnit.Framework;
using Unity.PerformanceTesting;

namespace SumBench.Tests
{
    // The same three methods written the way the Performance Testing docs suggest:
    // Measure.Method with the package defaults (auto warmup, auto iterations per measurement).
    public class SumPerfTests
    {
        private static long sink;

        [Test, Performance]
        public void ForLoop([Values(1_000, 100_000)] int length)
        {
            var values = SumCode.CreateValues(length);
            Measure.Method(() => sink = SumCode.ForLoop(values)).GC().Run();
        }

        [Test, Performance]
        public void Foreach([Values(1_000, 100_000)] int length)
        {
            var values = SumCode.CreateValues(length);
            Measure.Method(() => sink = SumCode.Foreach(values)).GC().Run();
        }

        [Test, Performance]
        public void Linq([Values(1_000, 100_000)] int length)
        {
            var values = SumCode.CreateValues(length);
            Measure.Method(() => sink = SumCode.Linq(values)).GC().Run();
        }
    }
}
