// Calls the real UniBench lambda (<>c.<Add>b__1_1 -> tail jump to SumCode_ForLoop) inside the release GameAssembly.dll,
// through an indirect call as a delegate would, then a non-inlined consume, to compare with calling SumCode_ForLoop directly.
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
typedef long long (*sum_fn)(void* array, void* method);
typedef long long (*lambda_fn)(void* self, void* instance, void* method);
static int cmp(const void* a, const void* b) { double x=*(double*)a, y=*(double*)b; return x<y?-1:x>y; }
static volatile long long last;
__attribute__((noinline)) static void consume(long long v) { last = v; }
int main(int argc, char** argv) {
    SetThreadAffinityMask(GetCurrentThread(), 1);
    SetPriorityClass(GetCurrentProcess(), HIGH_PRIORITY_CLASS);
    HMODULE h = LoadLibraryExA(argv[1], NULL, DONT_RESOLVE_DLL_REFERENCES);
    sum_fn direct = (sum_fn)((char*)h + 0x544990);
    lambda_fn lambda = (lambda_fn)((char*)h + 0x157680);
    lambda_fn volatile lp = lambda; sum_fn volatile dp = direct;
    int lengths[] = {100, 1000, 100000};
    LARGE_INTEGER freq; QueryPerformanceFrequency(&freq);
    for (int li = 0; li < 3; li++) {
        int n = lengths[li];
        unsigned char* arr = _aligned_malloc(0x20 + 4 * (size_t)n, 64);
        *(int32_t*)(arr + 0x18) = n;
        int32_t* v = (int32_t*)(arr + 0x20);
        srand(17); for (int i = 0; i < n; i++) v[i] = rand() % 2000 - 1000;
        unsigned char inst[32] = {0}; *(void**)(inst + 0x18) = arr;  // SumBenchmarks: values at +0x18
        int calls = 30000000 / n;
        enum { ROUNDS = 21 };
        double s[2][ROUNDS];
        for (int r = 0; r < ROUNDS; r++)
            for (int k = 0; k < 2; k++) {
                int f = (k + r) % 2;
                LARGE_INTEGER t0, t1;
                if (f == 0) { sum_fn d = dp; for (int c = 0; c < calls/10; c++) consume(d(arr, 0));
                    QueryPerformanceCounter(&t0); for (int c = 0; c < calls; c++) consume(d(arr, 0)); QueryPerformanceCounter(&t1); }
                else { lambda_fn l = lp; for (int c = 0; c < calls/10; c++) consume(l(0, inst, 0));
                    QueryPerformanceCounter(&t0); for (int c = 0; c < calls; c++) consume(l(0, inst, 0)); QueryPerformanceCounter(&t1); }
                s[f][r] = (double)(t1.QuadPart - t0.QuadPart) * 1e9 / freq.QuadPart / ((double)calls * n);
            }
        const char* names[2] = {"direct SumCode_ForLoop", "via UniBench lambda   "};
        for (int f = 0; f < 2; f++) { qsort(s[f], ROUNDS, sizeof(double), cmp);
            printf("n=%6d %s median %.4f ns/element\n", n, names[f], s[f][ROUNDS/2]); }
        _aligned_free(arr);
    }
    return 0;
}
