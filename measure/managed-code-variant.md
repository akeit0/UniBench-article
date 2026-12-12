# Unity 6.6 の性能テストでは、どの C# を測っているか

同じ場所に `new byte[64]` と書いても、Windows Mono の Player で実行すると、あるビルドでは割り当てが 0 B、別のビルドでは 96 B になりました。配列生成を `#if UNITY_ENABLE_CHECKS` で囲み、Unity 6000.6.11f1 の **Managed Code Variant** を Release から Checked に変えた実験です。どちらの C# にも最適化がかかっています。変わったのはコンパイル後に残った処理です。[検証コード](results/managed-variant-6000.6/UniBenchVariantProbe.cs) · [Release の生データ](results/managed-variant-6000.6/release/run.json) · [Checked の生データ](results/managed-variant-6000.6/checked/run.json)

## Development Build と Managed Code Variant

Unity 6.6 では、Development Build で Player 本体の構成を、ターゲット別の Managed Code Variant で C# に含める診断処理を指定します。Yucchiy さんの 6000.6.12f1 / macOS Mono での観察が分かりやすい例です。どちらも Development Build オンなのに、Checked では URP の Rendering Debugger を開けて、Release では開けませんでした。起動に必要なコードに `UNITY_ENABLE_CHECKS` というコンパイル条件があるためです。この違いは、自作のベンチマークが呼ぶゲームコードやパッケージにも及びます。[Yucchiy さんの実機検証](https://blog.yucchiy.com/2026/12/unity66-managed-code-variant.html) · [Unity 6.6 の移行ガイド](https://docs.unity.com/en-us/engine/6000.6/manual/upgrade-guides/upgrade-guide-unity66)

| バリアント | C# の最適化 | 計測対象のコードに生じる違い |
| --- | --- | --- |
| Release | オン | バリアント自体は診断用シンボルを追加しない |
| Instrumented | オン | `UNITY_INCLUDE_INSTRUMENTATION` と `ENABLE_PROFILER` に依存する計装が入る |
| Checked | オン | Instrumented に加え、`UNITY_ENABLE_CHECKS` や `UNITY_ASSERTIONS` に依存する検査が入る |
| Debug | オフ | Checked の検査・計装を含み、デバッガでステップ実行する構成になる |

この表はバリアントが追加する設定を示しています。6.6 の Development Build には移行期のシンボルもあり、Script Debugging をオンにすると C# は Debug 相当になります。たとえば下のテスト DLL では `DEBUG` と `/optimize+` が同時に指定されました。最適化の有無を知りたければ、そのアセンブリのコンパイル引数を確認できます。IL2CPP が生成した C++ のコンパイラ設定や、Burst ジョブの安全性チェックも別に確認する項目です。[Unity のバリアント仕様](https://docs.unity.com/en-us/engine/6000.6/manual/building-and-publishing/managed-code-variants) · [テスト DLL のコンパイル引数抜粋](results/managed-variant-6000.6/VariantTests-rsp-excerpt.txt)

## Unity Performance Testing は何を選ぶか

6000.6.11f1 同梱の **Unity Test Framework 1.8.0** では、標準の Player テストを開始すると `PlayerLauncherContextSettings` が元の設定を保存し、対象ターゲットを `ManagedCodeVariant.Checked` に変更します。テストのアサーションを有効にするためです。終了時には設定を復元します。`PlayerLauncher` は別途 `BuildOptions.Development` を指定し、Script Debugging がオンなら `AllowDebugging` も追加します。このため、実行後に Project Settings を開いて Release と表示されても、先ほどのテスト Player の設定を確認したことにはなりません。ここで扱うのは標準の Standalone Player 経路です。Editor 内の PlayMode テストは Editor 自身のコンパイル条件で動きます。[Unity Test Framework の Player ビルドとカスタマイズ](https://docs.unity.com/en-us/engine/6000.6/manual/programming-environment/test-framework-introduction/running-tests/reference-attribute-testplayerbuildmodifier)

**Performance Testing 6.6.0** の `Measure.Method(...).GC()` で、検査用の分岐に置いた配列生成を測りました。Windows x64、Mono、Script Debugging オフで、ウォームアップ後に 64 呼び出しを 1 サンプルとして 5 回採りました。

| 確認した場所 | 観測した結果 |
| --- | --- |
| Player 用テスト DLL のコンパイル引数 | `/optimize+`。`UNITY_ENABLE_CHECKS`、`UNITY_ASSERTIONS`、`UNITY_INCLUDE_INSTRUMENTATION`、`ENABLE_PROFILER` が定義された |
| 実行した Player のログ | `WindowsPlayer`、`Debug.isDebugBuild == true`。テスト DLL の最適化無効フラグは false で、上の四つの分岐をすべて通った |
| Performance Testing の JSON | `Player.Development = true`、`ScriptingBackend = Mono2x`。`Time.GC()` は 5 サンプルとも **1 件/呼び出し**。Managed Code Variant 名のフィールドはない |

`GC()` は現在のスレッドの `GC.Alloc` を数えます。この 1 件はテスト中に実際に生成した配列です。検査コードを外して配布する場合、この結果をそのまま出荷版の割り当て頻度には使えません。同じ Checked ビルドで変更前後を追う用途には使えます。[テストコード](results/managed-variant-6000.6/ManagedVariantProbe.cs) · [Player の出力を含むテスト結果](results/managed-variant-6000.6/test.xml) · [Performance Testing の JSON](results/managed-variant-6000.6/performance.json)

## 対応前の UniBench で欠けていた情報

UniBench の開発版 `cc78d44` でも、同じ条件で配列を生成するケースを測りました。Standalone の設定を `PlayerSettings.SetManagedCodeVariant` で変え、一方を Release、もう一方を Checked にしてそれぞれビルドしました。時間計測用は両方とも Development オフです。Mono の割り当て用は Development オンで別にビルドし、プロジェクトのスクリプトを `ScriptCompilationOptions.None` でコンパイルしたものに差し替えます。いずれの経路もこの版の UniBench はバリアントを明示設定しません。

| Standalone の設定 | 時間計測用 Player の記録 | 分岐の戻り値（全 5 バッチ） | 割り当て用 Player の記録 | 割り当て |
| --- | --- | ---: | --- | ---: |
| Release | `development=false`、`scripts=release` | 0 | `development=true`、`scripts=release` | 0 B/呼び出し |
| Checked | `development=false`、`scripts=release` | 64 | `development=true`、`scripts=release` | 96 B/呼び出し |

戻り値の 64 は配列の要素数です。96 B はこの Windows Mono のカウンターが記録した配列オブジェクトの割り当て量です。UniBench の `scripts` は実行中の UniBench アセンブリの `DebuggableAttribute` から最適化無効フラグを読んだ値で、schema 13 にバリアント名の専用欄はありません。実験のように両方が `release scripts` でも、呼び出される分岐は変わります。今回の各設定は 1 起動で、分岐と割り当てを識別するためのものです。Checked 一般の速度低下率は測っていません。当時の記録は [Release](results/managed-variant-6000.6/release/run.json) · [Checked](results/managed-variant-6000.6/checked/run.json)

## UniBench でビルド条件を比較する

Unity 公式のテストで見つけた割り当てが出荷時にも発生するかを確かめるため、UniBench に実効 Managed Code Variant の記録を加えました。Unity 6.6 以降ではターゲットの設定を引き継ぎ、Script Debugging の指定も反映して、ビルド時の値を Player に同梱します。Player が返した値は `build.json` と計測結果から確認できます。C# の最適化は独立した項目として表示します。

同じ Windows Mono で検査分岐を再計測しました。今回は時間用・割り当て用の両方の記録でバリアント名が読めます。Release と Checked のラベルを実験後に推定する必要がなくなりました。

| 保存結果で確認できる条件 | 時間用 Player | 割り当て用 Player | 1 呼び出しの割り当て |
| --- | --- | --- | ---: |
| Release、C# 最適化オン | Development オフ、戻り値 0 | Development オン、戻り値 0 | 0 B |
| Checked、C# 最適化オン | Development オフ、戻り値 64 | Development オン、戻り値 64 | 96 B |

この 2 回の結果を `compare --ci` に渡すと、既定では `managedCodeVariant` の差により `incompatible`（終了コード 1）になります。バリアント差を許可しても、独立に採った 2 回から得られるのは `descriptive`（終了コード 3）までです。Release の時間用 Player に Checked の割り当て用 Player を指定した場合も、異なる処理の時間とバイト数を一組にするのを拒否しました。[Release の保存結果](results/managed-variant-6000.6/schema14/release/run.json) · [Checked の保存結果](results/managed-variant-6000.6/schema14/checked/run.json)

次に、バリアント差そのものを測る実験として `--allow-change managedCodeVariant` を指定し、Release と Checked を 6 ブロックのペアで収集しました。事前に指定した回帰境界 5%、信頼水準 80% で時間の判定は `regression`（終了コード 2）でした。Checked 側だけに配列生成を入れたこのケースでの結果です。保存した 2 群からも同じ判定を再現できました。以下は記事リポジトリのルートで実行できます。[比較結果と判定条件](results/managed-variant-6000.6/schema14/paired/comparison.json)

```sh
unibench compare measure/results/managed-variant-6000.6/schema14/paired/baseline/run.json measure/results/managed-variant-6000.6/schema14/paired/candidate/run.json --format json
```

上のコマンドは収集時の条件で診断結果を表示します。品質検査を必須にしていなかったこの保存データに現在の CLI で `--ci` を付けると、`inconclusive`（終了コード3）になります。各側で空ハーネス比の起動間中央値を再計算すると、Release は100.8%、Checked は2.0%でした。現在の CI の既定では Release 側が80%の基準に達するので、新しく同じ条件を収集しても、この時間比だけで処理本体の回帰を断定しません。割り当ての差は上のバイト数で確認できます。[実行長と品質条件の検証](RESULTS.md#同じ110秒で実行の長さを選ぶ)

この対応の形式は schema 14、定常計測 protocol 12、起動計測 protocol 2 です。上の schema 14 の証跡は `3bccc2e` のコミット前に収集したため、収集元には親の `cc78d44` と `dirty` が記録されています。先の schema 13 の結果を再集計する場合は当時の CLI を使います。

Windows では 6000.3.28f1 Mono と 6000.6.11f1 IL2CPP（Entities あり）が `--release` 検証を、7000.0.0a23 CoreCLR が通常の smoke 検証を通過しました。6.3 と Editor のバリアント欄は `not-applicable` です。6.6 Mono ではターゲット設定が Release でも Script Debugging を有効にすると `Debug`・最適化オフと記録されることも確認しました。macOS・iOS の既出の実機結果は旧形式での検証です。[構成別の検証記録](https://github.com/akeit0/UniBench/blob/v0.2.0/docs/compatibility.md)

## 公式 Reporter で 6.6 の XML を比較する

この Windows Mono 実験で Test Framework が保存した [NUnit XML](results/managed-variant-6000.6/test.xml) を [Performance Benchmark Reporter 1.2.0 の配布版](https://github.com/Unity-Technologies/PerformanceBenchmarkReporter/releases/tag/1.2.0) に渡しました。Windows x64、.NET Core 3.1.32、`--failonbaseline` 有効です。入力にはテストの `output` に `##performancetestresult2` と `##performancetestruninfo2` が入っています。

| 基準と候補 | HTML の Time.GC()（平均、件/呼び出し） | HTML の Time（平均、ms、表示値） | 終了コード |
| --- | --- | --- | ---: |
| 同じ実測 XML を両側に渡す | 1.00 → 1.00 | 0.01 → 0.01 | 0 |
| 候補の GC の5サンプルを各1件から2件にしたコピーを渡す | 1.00 → 2.00 | 0.01 → 0.01 | 1 |

2行目は Reporter の動作確認用に保存値を変えた対照です。時間系列と入力環境はそのままにし、割り当ての集計欄も5サンプルと整合するように更新しました。失敗したのは `ManagedVariantProbe.CheckedAllocation` の `Time.GC()` で、Reporter の表示は `Aggregation: Average`、`Threshold %: 0.00`。この形式を読むコードは名前・単位・増減の向きをコピーし、集計方式と許容率には値を設定しません。そのため、この XML では既定の平均と許容率0が使われます。Reporter は有効桁をそろえて比較します。[XML の変換](https://github.com/Unity-Technologies/PerformanceBenchmarkReporter/blob/0aaef26/UnityPerformanceBenchmarkReporter/TestResultXmlParser.cs) · [サンプル群の既定値](https://github.com/Unity-Technologies/PerformanceBenchmarkReporter/blob/0aaef26/UnityPerformanceBenchmarkReporter/Entities/SampleGroup.cs) · [判定式](https://github.com/Unity-Technologies/PerformanceBenchmarkReporter/blob/0aaef26/UnityPerformanceBenchmarkReporter/PerformanceTestRunProcessor.cs)

配布 ZIP を展開し、記事リポジトリのルートで次を実行すると、元の XML はそのままに、一時ディレクトリで両ケースの終了コードと HTML の2系列を照合できます。3.1 ランタイムのホストを明示する場合は `--dotnet <dotnet.exe>` を付けます。

```sh
python measure/reporter_replay.py <展開先>/UnityPerformanceBenchmarkReporter.dll
```

## 手元で再現する

修正後の UniBench をチェックアウトし、リポジトリのルートで `python validation/managed_variant.py --editor-version 6000.6.11f1` を実行すると、2 構成のビルド、割り当てと戻り値の照合、比較の拒否・明示許可、保存結果の再生までを確認できます。[検証スクリプト](https://github.com/akeit0/UniBench/blob/v0.2.0/validation/managed_variant.py)

1. Unity 6000.6.11f1 で Windows x64 / Mono を選びます。Performance Testing 6.6.0 のテストアセンブリに上の `ManagedVariantProbe.cs` を置き、Script Debugging をオフにします。`-runTests -testPlatform StandaloneWindows64 -testFilter ManagedVariantProbe.CheckedAllocation -testResults test.xml -perfTestResults perf.json` で Player を起動します。
2. UniBench 側では上の `UniBenchVariantProbe.cs` をプロジェクトの `Assets` に置きます。Standalone の Player Settings → Other Settings → Optimization → Managed Code Variant を Release にして次のコマンドを実行します。Checked に切り替えたら出力先を変えて同じコマンドを繰り返します。

```sh
unibench run --project <project> --editor-version 6000.6.11f1 --backend mono --case variant/checked-allocation --allocations --headless --launches 1 --batches 5 --warmup-ms 30 --target-ms 2 --out <output>
```

記事冒頭の ForLoop と Foreach の比は **6000.3.28f1** の観測値です。6.6 の Checked でその比が再現するかは別の実験になります。6.6 以降で出荷時の性能を比較するなら、対象・比較元の両方に、Unity のパッチ、バックエンド、Development Build、ビルド時の Managed Code Variant、Script Debugging を記録します。IL2CPP なら C++ コンパイラ設定、Burst を使うなら実際の安全性チェック状態もそろえます。これで「同じ処理にかかる時間の差」と「片方で検査処理が増えた差」を切り分けられます。[元の Sum 計測の条件](RESULTS.md#計測方法)
