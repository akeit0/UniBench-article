# Unity ベンチマークの実測データと再現手順

[Zenn の記事「Unity で信頼できる性能比較を手軽に行うために、ベンチマーク CLI『UniBench』を試作した」](https://zenn.dev/aakei/articles/unity-player-benchmarks) で使ったサンプルと測定記録です。

**[UniBench 0.2.0 を入手する](https://github.com/akeit0/UniBench/releases/tag/v0.2.0)** ・ [Unity パッケージの導入](https://github.com/akeit0/UniBench/blob/v0.2.0/docs/benchmarks.md#install-the-unity-package) ・ [既存ツールの比較](comparison.md)

## 記事の結果を手元で確かめる

Unity がなくても、.NET 10 SDK と [UniBench CLI 0.2.0](https://github.com/akeit0/UniBench/blob/v0.2.0/docs/build.md#install-the-cli-from-a-release) があれば再集計できます。表の ZIP を**それぞれ別のフォルダーに展開**し、各フォルダーの中でコマンドを実行します。

| 確かめたいこと | Windows x64 の記録 | コマンド |
| --- | --- | --- |
| 3 実装の時間と同一コードの注記 | [IL2CPP・各 1 起動](https://raw.githubusercontent.com/akeit0/UniBench-article/main/measure/results/codegen-0.2.0/suite.zip) | `unibench report suite.json --format md` |
| 起動間のばらつきと精度 | [IL2CPP・予備 3 起動＋本測定 6 起動](https://raw.githubusercontent.com/akeit0/UniBench-article/main/measure/results/codegen-0.2.0/linq-auto.zip) | `unibench report suite.json --format md` |
| 変更前後の比較 | [Mono・12 ペア](https://raw.githubusercontent.com/akeit0/UniBench-article/main/measure/results/windows-sum-0.2.0.zip) | `unibench compare baseline/run.json candidate/run.json --ci --timeline` |
| 起動時間 | [Mono・10 起動](https://raw.githubusercontent.com/akeit0/UniBench-article/main/measure/results/windows-startup-0.2.0.zip) | `unibench report run.json` |

最初の表では `ForLoop` が 0.282、`Foreach` が 0.287 ns/要素で、両方に `same native code` と表示されます。2 番目の実験は中央値 9.671 ns/要素で、2% の精度目標を満たせず `insufficient` でした。3 番目の時間比は 0.9970 倍、4 番目の起動時間の中央値は 238.554 ms です。

## 記事の各節に対応する資料

| テーマ | コードと記録 |
| --- | --- |
| BenchmarkDotNet の測り方と統計 | [ベンチマーク](measure/BdnSum/Program.cs) ・ [Pilot から本測定まで](measure/results/bdn.txt#L649-L739) ・ [集計表](measure/results/bdn.txt#L838-L869) |
| Unity Performance Testing | [テスト](measure/SumProject/Assets/PerfTests/SumPerfTests.cs) ・ [計測 JSON](measure/results/ptf-player-mono-PerformanceTestResults.json) ・ [NUnit XML](measure/results/ptf-player-mono-TestResults.xml) |
| IL2CPP と Burst の生成コード | [CLI の再現手順と Burst の診断](measure/results/codegen-0.2.0/README.md) ・ [生成 C++ と x64](measure/results/codegen-0.2.0/il2cpp.md) |
| Unity 6.6 のビルド設定とアロケーション | [Managed Code Variant の検証と公式 Reporter の再生](measure/managed-code-variant.md) |
| 起動をまたぐ集計と判定 | [各起動の値と中央値](measure/results/codegen-0.2.0/README.md#linq-の起動ごとの中央値と精度) ・ [比較の統計と再解析](verification.md) |
| Player の起動時間 | [開始・終了の定義と全 10 回の値](measure/RESULTS.md#windows-mono-で起動時間を測る) |

## 自分の環境で測り直す

- **UniBench** で記事の最初の表を作るには、[パッケージ同梱の Compare Implementations](https://github.com/akeit0/UniBench/blob/v0.2.0/docs/benchmarks.md#compare-implementations) を使います。
- **Unity 公式テストと BDN** で共通の C# を測るには、[サンプルの実行手順](measure/README.md)を参照してください。入力、指標、実行環境の違いは [実験別の記録](measure/RESULTS.md) にまとめました。
- **統計の計算を追う**場合は、[Python スクリプトと入力データ](verification.md#保存データを再計算する)を使えます。[指標と計測範囲の読み方](benchmark-reading.md)も参照してください。

## 記録の範囲

冒頭の 4 件は 0.2.0 の公開準備中に収集し、公開用の 0.2.0 で再生を確認しました。開発過程の検証には 0.1.0 や旧形式の記録も含まれます。記事の実験を区別できるよう、記録に残っているビルド ID、ツールの版や開発中のコミット識別子は保持しています。

公開用に、端末名やローカルの絶対パスを置き換え、Editor の生ログやビルド成果物を除きました。測定値と起動順は保持しています。`run.json` を単独で移動すると読み込めないものがあるため、展開したディレクトリ構成を保ってください。
