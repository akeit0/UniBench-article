using System.Linq;

namespace SumBench
{
    // The code under test. Every harness (UniBench, Unity Performance Testing, BenchmarkDotNet)
    // calls these exact methods so that only the harness and the runtime differ.
    public static class SumCode
    {
        public static int[] CreateValues(int length)
        {
            var random = new System.Random(17);
            var values = new int[length];
            for (int i = 0; i < values.Length; i++) values[i] = random.Next(-1000, 1000);
            return values;
        }

        public static long ForLoop(int[] values)
        {
            long sum = 0;
            for (int i = 0; i < values.Length; i++) sum += values[i];
            return sum;
        }

        public static long Foreach(int[] values)
        {
            long sum = 0;
            foreach (int value in values) sum += value;
            return sum;
        }

        public static long Linq(int[] values) => values.Sum(v => (long)v);
    }
}
