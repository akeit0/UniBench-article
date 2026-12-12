# 共通サンプルの実行手順

[目次](../README.md) ・ [実験条件と集計値](RESULTS.md)

[SumCode.cs](SumProject/Assets/SumCode/SumCode.cs) に入力生成と 3 種類の合計処理があります。10 万要素の期待値は −288708 です。ここではリポジトリのルートから実行します。

## BenchmarkDotNet

.NET 10 SDK で次を実行します。既存の [Windows の実行記録](results/bdn.txt) は .NET 10.0.14、BenchmarkDotNet 0.15.8 で取得しました。

```sh
dotnet run -c Release --project measure/BdnSum -- --filter "*"
```

BDN の時間は配列 1 個を合計する時間です。UniBench の例と同じ ns/要素に換算するには、単位を ns にそろえて `Length` で割ります。平均と中央値の違いは残ります。

## Unity Performance Testing

Unity Hub で [SumProject](SumProject/) を開き、依存パッケージを解決します。収集時は Unity 6000.3.28f1、Performance Testing 3.2.1、Test Framework 1.6.0 を使いました。ローカル参照だった UniBench は公開タグを参照するよう変更しました。エディターで再生成される設定は省略しています。

Editor を閉じ、Windows の Git Bash で次を実行します。別の Editor を使う場合は環境変数 `UNITY_EDITOR` に実行ファイルのパスを指定します。

```sh
sh measure/run_perftests.sh "$PWD/measure/SumProject" sum StandaloneWindows64
```

出力は `artifacts/` の NUnit XML、計測 JSON、ローカル確認用のログです。Editor のログには認証情報が含まれる場合があります。共有するときは必要な計測結果だけを選んでください。

## UniBench

同じプロジェクトには [UniBench のケース登録](SumProject/Assets/Benchmarks/SumBenchmarks.cs) もあります。この検証版は入力のハッシュも照合するため、パッケージ同梱サンプルとは `inputId` が異なります。

```powershell
$project = (Resolve-Path ./measure/SumProject).Path
$player = unibench build --project $project --backend il2cpp
unibench run --player $player --filter 'Sum.*(Length=100000)' --short --headless
```

Burst の例は Unity 6.6 以降で使います。[コードと設定](results/codegen-0.2.0/README.md#burst-inspector-で-arm64-向けのループを確認する)を確認してください。
