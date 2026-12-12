# UniBench 0.2.0 で計測結果と生成コードを照合する

2026-12-12、Windows x64、Intel Core i7-13700F。0.2.0 公開前のローカル版を使用しました。ビルダーの基点は `76f97ea` で未コミットの変更を含みます。以下の 2 つは別プロジェクトの実験です。

## IL2CPP で生成した二つの関数と x64 のアドレス

Unity 6000.3.28f1 のプロジェクトに UniBench パッケージの [Compare Implementations](https://github.com/akeit0/UniBench/blob/v0.2.0/Packages/com.akeit0.unibench/Samples~/CompareImplementations/SumBenchmarks.cs) をインポートしました。IL2CPP Release、OptimizeSpeed、ストリッピング Minimal、Incremental GC 有効、描画なし。配列は `Random(17)` で作り、`long` の合計が −288708 になることを確認します。

```powershell
$player = unibench build --project "C:/work/My Game" --backend il2cpp
unibench run --player $player --filter 'Sum.*(Length=100000)' --short --headless
unibench codegen $player 'SumBenchmarks.For*' --cpp
unibench codegen $player 'SumBenchmarks.For*' --asm
```

| ケース | 1 要素あたりの中央値 | Ratio | GameAssembly.dll 内のアドレス |
| --- | ---: | ---: | --- |
| ForLoop | 0.282 ns | 1.00 | `0x1805D9710` |
| Foreach | 0.287 ns | 1.02 | `0x1805D9710` |
| Linq | 9.577 ns | 33.9 | 今回のフィルターの対象外 |

各ケース 1 起動、ウォームアップ後に 5 バッチ。最初の 2 ケースのメソッド本体は [C++ では別の関数、リンク後の x64 では同じ位置](il2cpp.md) でした。呼び出し側やプロセスの状態まで同じとは限りません。アドレスはこのビルド固有です。[別ビルドで配置や呼び出し方を変えた検証](../../../verification.md#生成された機械語が同じでも時間が違う)と区別してください。

[suite.zip](suite.zip) を展開し、次のコマンドで結果表と `same native code` の注記を再表示できます。各 `run.json` の実行ファイルの絶対パスを `Benchmark.exe` に置き換えました。計測値と試行ごとのファイルはそのままです。生成コードを再取得するにはビルド成果物とシンボルも必要です。

```sh
unibench report suite.json --format md
```

## LINQ の起動ごとの中央値と精度

上と同じ IL2CPP ビルドで `--short` を外し、`Linq` だけを実行しました。配列全体の合計 1 回は 10 万要素分の仕事です。BDN の [同じ式を測った別の実験](../bdn.txt#L822-L828) は 1 回の合計あたりの平均、こちらは 1 要素あたりの中央値です。

```powershell
unibench run --player $player --filter 'Sum.Linq(Length=100000)' --headless
```

[linq-auto.zip](linq-auto.zip) を展開して `unibench report suite.json --format md` を実行します。`suite.zip` と同名のファイルがあるので別の場所に展開してください。各 `run.json` の実行ファイルのパスは `Benchmark.exe` に置き換えました。

- `case-0001/preliminary/` に予備計測 3 起動、`case-0001/run.json.trials/` に本測定 6 起動を収録しています。
- `case-0001/auto.json` に予備計測から決めた条件と結果が入っています。1 バッチの目標 25 ms、ウォームアップは最低 6 バッチかつ 250 ms、本測定は各 15 バッチです。
- 予備計測では、起動ごとの中央値の対数の分散から本測定に必要な起動数を見積もります。これは測定時間を決めるための近似です。精度は別に取得した本測定の値だけで確認します。

### 起動順の値を再計算する

ZIP の展開先で次の Python コードを実行すると、保存したカウンターの値から起動ごとの中央値を求められます。`frequency` は 1 秒あたりの tick 数です。

```python
from pathlib import Path
import json
from statistics import median

case = Path("case-0001")
launches = []
for path in sorted((case / "run.json.trials").glob("*.json")):
    data = json.loads(path.read_text(encoding="utf-8"))["data"]
    batches = [
        b["ticks"] * 1e9 / data["frequency"] / b["invocations"] / 100_000
        for b in data["measured"]
    ]
    launches.append(median(batches))

print(launches)
print(median(launches))
```

| 本測定の起動順 | 中央値（ns/要素） |
| --- | ---: |
| 1 | 9.8304375 |
| 2 | 9.918 |
| 3 | 9.67871875 |
| 4 | 9.6628125 |
| 5 | 9.6494375 |
| 6 | 9.58928125 |

6 個の中央値は 9.670765625 ns/要素です。CLI の [Perfolizer を呼ぶ箇所](https://github.com/akeit0/UniBench/blob/v0.2.0/src/UniBench.Cli/Statistics.cs) は Hyndman–Fan の Type 7 を使います。ここでの中央値は、昇順で 3 番目と 4 番目を平均した値です。

[単体計測の区間の計算](https://github.com/akeit0/UniBench/blob/v0.2.0/src/UniBench.Cli/AutoRun.cs) は各起動の独立性と分布の安定を仮定します。今回の 6 個で 95% 以上の信頼水準を確保する両側区間は、最小値 9.58928125 から最大値 9.918 までです。6 個全てが母中央値の片側に来る確率は、連続分布で両側合わせて 2/64。両端を一つずつ内側に寄せると区間の被覆率は 1 − 2 × (1 + 6) / 64 = 78.125% になります。

目標の範囲は中央値を 1.02 で割った 9.481143 から 1.02 倍した 9.864181 までです。上端が範囲を超えたため `insufficient` となり、収集時の終了コードは 3、保存結果の表示は 0 でした。この 2% は単体計測の精度目標です。別の実装との比較に用いる許容幅は `compare` で指定します。

## Burst Inspector で ARM64 向けのループを確認する

Unity 6000.6.11f1 で UniBench を導入し、[BurstSum.cs](../../SumProject/Assets/Benchmarks/BurstSum.cs) を Assets に置きました。Standalone の Scripting Define Symbols に `UNIBENCH` を追加し、Editor を閉じて実行しました。`NativeArray<int>` の 0〜1023 を `int` に加算するコードです。`BurstDiscard` の付いた関数はマネージド実行時に合計値を −1 にするので、ベンチマーク実行時には期待値 523776 と区別できます。

```powershell
$burstProject = "C:/work/BurstProbe"
unibench codegen --burst $burstProject
unibench codegen --burst $burstProject BurstSum.Sum --cpu ARMV8A_AARCH64 --format asm
unibench codegen --burst $burstProject BurstSum.Sum --cpu ARMV8A_AARCH64 --format diagnostics
```

以下は Windows 上の Editor で指定 CPU 向けに生成した出力の抜粋です。関数名のハッシュでアセンブリと診断を対応付けられます。配列の読み取り検査を含むこのループでは、`.LBB0_2` の `ldr w8` と `add w21` が 1 要素ずつ処理しています。先頭の `q0` などのレジスターを使ったコピーは整数和をまとめて計算する命令ではありません。

```asm
b4d941efcaf716fd32689ebeccd0d630:
.seh_proc b4d941efcaf716fd32689ebeccd0d630
        sub        sp, sp, #112
        .seh_stackalloc        112
        stp        x19, x20, [sp, #64]
        .seh_save_regp        x19, 64
        stp        x21, x22, [sp, #80]
        .seh_save_regp        x21, 80
        stp        x29, x30, [sp, #96]
        .seh_save_fplr        96
        add        x29, sp, #96
        .seh_add_fp        96
        .seh_endprologue
        ldp        q0, q1, [x0]
        stp        q0, q1, [sp]
        ldr        q0, [x0, #32]
        ldr        w8, [sp, #8]
        str        q0, [sp, #32]
        cbz        w8, .LBB0_8
        adrp        x8, "Unity.Collections.LowLevel.Unsafe.AtomicSafetyHandle::CheckReadAndThrowNoEarlyOut_Injected_Ptr"
        mov        x19, x0
        mov        x20, xzr
        ldr        x22, [x8, :lo12:"Unity.Collections.LowLevel.Unsafe.AtomicSafetyHandle::CheckReadAndThrowNoEarlyOut_Injected_Ptr"]
        mov        w21, wzr
        b        .LBB0_3
.LBB0_2:
        ldp        q0, q1, [x19]
        ldr        x8, [sp]
        ldr        w8, [x8, x20, lsl #2]
        add        x20, x20, #1
        stp        q0, q1, [sp]
        ldr        q0, [x19, #32]
        ldr        w9, [sp, #8]
        add        w21, w8, w21
        str        q0, [sp, #32]
        cmp        x20, x9
        b.hs        .LBB0_9
.LBB0_3:
        ldp        q0, q1, [x19]
        stp        q0, q1, [sp]
        ldr        q0, [x19, #32]
```

```text
---------------------------
Remark Type: Analysis
Message:     NativeArray`1_CheckElementReadAccess:0:0: loop not vectorized: Control flow cannot be substituted for a select
Pass:        loop-vectorize
Remark:      NoCFGForSelect
Function:    b4d941efcaf716fd32689ebeccd0d630
```

この結果だけで、検査を外せばベクトル化されるか、実際の端末に出荷したバイナリにどの命令が入るかは分かりません。[別環境での Burst Inspector の記録](../../RESULTS.md#burst-inspector-で整数和のループを調べる)も参照してください。
