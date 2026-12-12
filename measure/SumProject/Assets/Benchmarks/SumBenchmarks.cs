using System;
using System.Security.Cryptography;
using UniBench;

[assembly: UnityEngine.Scripting.AlwaysLinkAssembly]

namespace SumBench
{
    public static class SumBenchmarks
    {
        [BenchmarkRegistration]
        internal static void Configure(BenchmarkSuite suite)
        {
            Add(suite, 1_000, 45_907L, "e012bec775a443571886df176d7305017b434b5f51ae3dfeabcdbbae1c5ecc0b");
            Add(suite, 100_000, -288_708L, "caab358d97c743cce14ba8034e98d13a9975a978a0c9f106051655e476bed58d");
        }

        private static void Add(BenchmarkSuite suite, int length, long expected, string sha256)
        {
            var validate = Expect.Equal(expected);
            suite.Group("Sum", CaseParameters.Of(("Length", length)), unit: "element", inputId: "sha256:" + sha256)
                .Setup(() => CreateCheckedValues(length, sha256))
                .Baseline("ForLoop", SumCode.ForLoop, validate, operationsPerInvoke: length)
                .Add("Foreach", SumCode.Foreach, validate, operationsPerInvoke: length)
                .Add("Linq", SumCode.Linq, validate, operationsPerInvoke: length);
        }

        private static int[] CreateCheckedValues(int length, string sha256)
        {
            int[] values = SumCode.CreateValues(length);
            // Canonical input bytes: signed 32-bit integers in little-endian order.
            byte[] bytes = new byte[length * sizeof(int)];
            for (int i = 0; i < length; i++)
                for (int j = 0; j < sizeof(int); j++)
                    bytes[sizeof(int) * i + j] = (byte)(values[i] >> (8 * j));
            using var sha = SHA256.Create();
            string digest = BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
            if (digest != sha256) throw new InvalidOperationException("Unexpected Sum input SHA-256: " + digest);
            return values;
        }
    }
}
