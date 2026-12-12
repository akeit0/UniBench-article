# 比較表: Unity Performance Testing / Profiler API / BenchmarkDotNet / UniBench

[資料の目次](README.md) ・ [記事本文](https://zenn.dev/aakei/articles/unity-player-benchmarks)

UniBench の列は、リポジトリの README.md と docs/design.md（v0.1.0）をもとに、開発ブランチで追加・検証した機能（iOS 対応、予備計測からの回数の見積もり、実験定義の書き出しと再実行、同じプレイヤー内のケース比較、入力と結果の検証、ビルドの来歴、熱状態の記録）を追記しています。そのほかの列の出典は research-notes.md を見てください。「?」は未確認の項目です。

| 観点 | Unity Performance Testing | Profiler API (Marker/Recorder) | BenchmarkDotNet | UniBench |
|---|---|---|---|---|
| 計測対象のランタイム | Editor、または標準 Test Runner がビルドした Development プレイヤー | Editor / Player。使えるマーカーはビルド時の計装とランタイムに依存 | CoreCLR / .NET Framework / Mono（**Unity は不可**） | デスクトッププレイヤー（Mono / IL2CPP / CoreCLR）と iOS 実機（IL2CPP）。時間計測用は Development オフ |
| スクリプトの最適化とバリアント | 6000.6.11f1 の標準テスト Player は通常 Checked。Windows Mono で最適化オンを確認。Performance Testing 6.6.0 の JSON にはバリアント名の欄がない | Unity 6.6 は Instrumented・Checked でも C# の最適化が有効 | Release ビルド | 開発版は C# の最適化状態と実効 Managed Code Variant を別々に記録。意図したバリアント差は `--allow-change managedCodeVariant` で宣言する。[実測と比較判定](measure/managed-code-variant.md#unibench-でビルド条件を比較する) |
| プロセス分離 | 今回の `Measure.Method` の9サンプルは1起動内で反復 | なし | ベンチマークごとに別プロセス | 単体の `run` は予備3起動から独立した本計測を計画。`compare --ci` は既定12起動ペア。Editor の batch は 1 プロセス内で順次実行 |
| 回数の自動調整 | 約 100 ms 分の反復 | なし | Pilot（倍々に増やす） | バッチ時間とタイマー分解能から反復数を決め、ウォームアップ後に再校正。固定比較の目標は10 ms、単体の自動計測は25 msから開始 |
| ウォームアップ | 100 ms または 3 回 | なし | 収束判定あり | 固定比較では最低8バッチ・500 ms、単体の自動計測は最低6バッチ・250 msから開始。ドリフトが10%を超える間は継続。最低時間は最大60秒まで指定でき、打ち切り時は不安定と記録。[実行時間の設定と実測](measure/RESULTS.md#約2-ns-の処理をどう測るか) |
| オーバーヘッドの扱い | なし | なし | 空メソッドの中央値を実測から差し引く | 空ハーネスの中央値、実測に対する割合、差し引いた参考値を表示。起動ペアの判定には実測時間を使用 |
| イテレーション間の GC | ? | なし | MemoryCleanup | 計測バッチの前に GC.Collect と finalizer 待ちを行う（計測外） |
| 割り当ての計測 | GC.Alloc の**回数**（スレッド単位） | GC Allocated In Frame（**Dev のみ**） | MemoryDiagnoser（バイト／op） | デスクトップでバイト／op。CoreCLR はスレッドカウンター、Mono/IL2CPP は release スクリプトを差し込んだ別の割り当て用プレイヤー |
| 統計 | median/min/max/std、動的な計測回数 | なし | mean/error/stddev/median、外れ値の扱いを設定可能。0.15.8 の比較列は Mann–Whitney 検定と許容幅を使用。[比較列の実装](https://github.com/dotnet/BenchmarkDotNet/blob/v0.15.8/src/BenchmarkDotNet/Columns/StatisticalTestColumn.cs) | ホストの中央値・分位点は Perfolizer。回帰判定には起動ペア内の時間比と、均衡した AB/BA 割り当てから求めた共通時間倍率の符号区間を使用。[誤判定率と検出率](measure/RESULTS.md#windows-の-aa-と既知の低速化) |
| ビルド間の比較・CI | 別配布の Reporter 1.2.0 は6.6の実測 XML を読み込み、平均・許容率0%で比較。同一データは終了0、割り当てだけを1件から2件にした対照は終了1。[実行記録](measure/managed-code-variant.md#公式-reporter-で-66-の-xml-を比較する) · [判定式](https://github.com/Unity-Technologies/PerformanceBenchmarkReporter/blob/0aaef26/UnityPerformanceBenchmarkReporter/PerformanceTestRunProcessor.cs) · [終了コード設定](https://github.com/Unity-Technologies/PerformanceBenchmarkReporter/blob/0aaef26/UnityPerformanceBenchmarkReporter/OptionsParser.cs) | Profile Analyzer（手作業） | ResultsComparer は保存済みの BDN 結果を相対・絶対のしきい値で比較。[使い方](https://github.com/dotnet/performance/blob/main/src/tools/ResultsComparer/README.md) | `compare`: AB/BA をランダムな順でペア実行し、しきい値つきの判定を exit code で返す。同じプレイヤー内の 2 ケースも比べられる。`pilot` で予備計測から本計測のペア数を見積もり、`plan` で順番と条件を実験定義に書き出して再実行できる。セッション中のドリフトと実行順の影響は、判定とは別に注意書きで出す |
| 条件の取り違え防止 | 別配布の Reporter は基準と一致する構成を比較。6.6 の実効バリアントは別途確認 | なし | 環境情報を表示 | バックエンド、Burst、IL2CPP 設定、ストリッピング、GC 設定などが違うと比較を拒否する（`--allow-change` で明示すれば可）。ケース比較では入力 ID と期待結果の検証ルールが一致することを確認する。CLI ビルドは実際のビルド入力のハッシュも記録する。定常計測のペア再生では起動トークンの重複を拒否する |
| フレームの計測 | Measure.Frames（実時間） | フレームの区間 | 対象外 | PlayerLoop のフェーズ別タイムスタンプ。captureDeltaTime で 1 フレームの仕事量を固定し、vsync をオフにする |
| 複数フレームにまたがる非同期処理 | 自分で書く（UnityTest + yield） | 対象外 | 対象外 | `Operation`（AsyncOperation / Awaitable / Task / IEnumerator）。初回と 2 回目以降を分けて出す |
| 起動時間 | 不可 | 不可 | 対象外 | `startup`: デスクトップで新しいプロセスの起動から AfterSceneLoad まで |
| ECS / Burst | Dev ビルド上で計測 | マーカーで可 | 不可 | `BenchmarkWorld` で指定したシステムだけを Tick する。ジョブの完了まで含めて測る |
| 書き方 | NUnit テスト + Measure API | コードにマーカーを埋める | 属性（[Benchmark]、[Params]） | 通常の C# でケース・入力・期待値を登録する。引数なしの単独メソッドには `[Benchmark]` も使える |
| 結果の再解析 | JSON | キャプチャファイル | JSON / CSV / MD など | `run.json` と同梱の `run.json.trials/` から再集計できる。現行の出力はテキスト、Markdown、GitHub 用 JSON、Unity 用 JSON |
| 対応プラットフォーム | Unity が対応する全環境 | 全環境 | .NET の対応環境 | win-x64、macos-arm64。開発ブランチでは ios-arm64 の定常計測を [iPhone 14 で検証](measure/RESULTS.md#iphone-14-での実機検証) |
| 対応 Unity | 広い | 広い | — | **6000.3 以上**（Unity Pipeline が必要） |
| 計測前の準備の手軽さ | Test Runner から実行するだけ | コードにマーカーを足すだけ | dotnet run | batch の試行は Editor でも可能。出荷条件を測るにはプレイヤーをビルドする（Library キャッシュあり）。iOS は Xcode で署名して実機にインストールする |

## 何を繰り返すと、どの差が分かるか

**一つの起動での処理時間。** Windows Mono の10万要素の Sum では、公式の `Measure.Method(...).GC().Run()` が ForLoop の時間を9個保存しました。各値は複数呼び出しの合計時間を呼び出し回数で割った値です。中央値は60.41 µs、最小59.37 µs、最大61.30 µs。Foreach の中央値は46.12 µsで、この Development Player の実行中に観測した比は0.76倍でした。元のサンプルを見れば、一つの遅い測定だけがその差を作ったのかも調べられます。[テストコード](measure/SumProject/Assets/PerfTests/SumPerfTests.cs) · [公式の結果 JSON](measure/results/ptf-player-mono-PerformanceTestResults.json)

公式には `DynamicMeasurementCount` もあります。指定すると、同じテスト内の反復から推定する平均の相対誤差を使って測定回数を選べます。この Sum は既定の固定9サンプルを使いました。呼び出しをまとめることは、短い処理をタイマーで測るのに役立ちます。起動ごとの揺れも問いに含めるには、公式のテストでも Player の再起動と変更前後の実行順を実験に組み込みます。[Unity 公式の Measure.Method](https://docs.unity3d.com/Packages/com.unity.test-framework.performance@3.2/manual/measure-method.html) · [3.2.1 の実装とこの記事の設定](measure/RESULTS.md#performance-testing-の既定の計測方法ソースで確認したこと)

**変更前後で何倍になったか。** UniBench の `compare` では、A と B を近い時刻に1回ずつ起動し、各起動のバッチ中央値から B/A を一つ求めます。AB 順と BA 順を均衡させるため、後から走る方が有利な状況でも、その有利さがいつも B に乗ることを避けられます。iPhone 14 の Release Player で同じ入力の ForLoop と Foreach を比べた40ペアでは、推定比は0.9956倍、95%区間は0.9820〜1.0026倍でした。この端末・ビルドでは5%超の低速化を懸念する根拠は薄く、区間には等速も含まれます。Windows の0.76倍とは端末もビルドも違うので、二つの数値の開きをツールの精度差に換算することはできません。[iPhone の起動ペアと区間](measure/RESULTS.md#iphone-14-で-forloop-と-foreach-をペア比較する)

**その比較はどのくらいの差を拾えたか。** Windows IL2CPP の同じチャンク生成を両側で測った16実験では、5%境界で誤って回帰としたのは0件。各実験の候補側の保存時間を一律6%増やし、時間比の区間だけで再解析すると、15件で回帰を検出しました。前者は実機の A/A、後者は同じノイズを残した再解析です。これはその条件での感度を確かめる対照実験です。別の端末や再ビルド後まで同じ検出率を見込むには、そこでのばらつきと、ビルドごとに固定されるコード配置の影響も測る必要があります。[16実験の全結果と前提](measure/RESULTS.md#windows-の-aa-と既知の低速化)

## この表をどう使うか

既存の性能テストを Development プレイヤーで継続しているチームは、同じ環境で変更前後の傾向を追えます。遅いフレームを見つけて原因を絞る作業には Profiler が向きます。リリース IL2CPP でも同じ差が出るかを知りたい段階で、その仕事を出荷条件のプレイヤーに移します。今回の Windows の比較ではビルド設定、ハーネス、集計方法がすべて同じだったわけではなく、Dev Mono で見えた差の原因をスクリプト最適化だけに帰すことはできません。[同じ Sum を四つの方法で測った結果](measure/RESULTS.md#計測方法)

.NET ライブラリそのものの改善を判断するなら、その利用先と同じランタイム上で BenchmarkDotNet を使えます。Unity プレイヤーで既存実装を置き換える判断には、その端末の時間・仕事量と許容幅が要ります。どこまで測れば判断できるかは[記事本文](https://zenn.dev/aakei/articles/unity-player-benchmarks)にまとめました。

今回の Windows Mono の標準テストでは、一つの NUnit 実行に Sum の6ケースが入りました。同梱の Test Framework 1.6.0 の `UnityEngine.TestRunner/TestRunner/PlaymodeTestsController.cs` を読むと、`Run()` はフィルターに一致するテスト群を Player 内の一つの runner に渡します。また、Performance Testing 3.2.1 の固定回数のフレーム計測は `yield return null` を時計で挟みます。測定数の上書きは回数とウォームアップに作用し、ここでは VSync と目標フレームレートを変更しません。したがって、フレームの待ち時間を含めて比較するときは、テスト側の描画条件もそろえます。[6ケースの NUnit XML](measure/results/ptf-player-mono-TestResults.xml) · [実験に使ったパッケージのバージョン](measure/SumProject/Packages/manifest.json) · [フレーム計測の実装](https://github.com/needle-mirror/com.unity.test-framework.performance/blob/3.2.1/Runtime/Measurements/FramesMeasurement.cs)
