// Calls SumCode_ForLoop inside the real GameAssembly.dll of each player, at its real address.
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
typedef long long (*sum_fn)(void* array, void* method);
static int cmp(const void* a, const void* b) { double x=*(double*)a, y=*(double*)b; return x<y?-1:x>y; }
int main(int argc, char** argv) {
    // argv: cpu dllA rvaA dllB rvaB
    int cpu = atoi(argv[1]);
    if (cpu >= 0) SetThreadAffinityMask(GetCurrentThread(), 1ull << cpu);
    SetPriorityClass(GetCurrentProcess(), HIGH_PRIORITY_CLASS);
    sum_fn fns[2]; const char* names[2];
    for (int d = 0; d < 2; d++) {
        HMODULE h = LoadLibraryExA(argv[2 + 2*d], NULL, DONT_RESOLVE_DLL_REFERENCES);
        if (!h) { printf("load failed %lu\n", GetLastError()); return 1; }
        // DONT_RESOLVE_DLL_REFERENCES maps the image without running DllMain; the function needs no imports on its hot path.
        DWORD old; fns[d] = (sum_fn)((char*)h + strtoull(argv[3 + 2*d], NULL, 16));
        names[d] = argv[2 + 2*d];
        printf("fn%d at %p (%%64=%llu)\n", d, (void*)fns[d], (unsigned long long)((uintptr_t)fns[d] % 64));
    }
    int lengths[] = {100, 300, 1000, 3000, 10000, 100000};
    LARGE_INTEGER freq; QueryPerformanceFrequency(&freq);
    for (int li = 0; li < 6; li++) {
        int n = lengths[li];
        unsigned char* obj = _aligned_malloc(0x20 + 4 * (size_t)n, 64);
        *(int32_t*)(obj + 0x18) = n;
        int32_t* v = (int32_t*)(obj + 0x20);
        srand(17); for (int i = 0; i < n; i++) v[i] = rand() % 2000 - 1000;
        long long expected = 0; for (int i = 0; i < n; i++) expected += v[i];
        int calls = 30000000 / n;
        enum { ROUNDS = 21 };
        double s[2][ROUNDS];
        for (int r = 0; r < ROUNDS; r++)
            for (int k = 0; k < 2; k++) {
                int f = (k + r) % 2;
                volatile long long sink = 0;
                for (int c = 0; c < calls / 10; c++) sink = fns[f](obj, 0);
                LARGE_INTEGER t0, t1; QueryPerformanceCounter(&t0);
                for (int c = 0; c < calls; c++) sink = fns[f](obj, 0);
                QueryPerformanceCounter(&t1);
                if (sink != expected) { printf("bad sum\n"); return 1; }
                s[f][r] = (double)(t1.QuadPart - t0.QuadPart) * 1e9 / freq.QuadPart / ((double)calls * n);
            }
        for (int f = 0; f < 2; f++) {
            qsort(s[f], ROUNDS, sizeof(double), cmp);
            printf("cpu=%d n=%6d fn%d median %.4f ns/element (min %.4f max %.4f)\n", cpu, n, f, s[f][ROUNDS/2], s[f][0], s[f][ROUNDS-1]);
        }
        _aligned_free(obj);
    }
    return 0;
}
