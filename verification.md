# UniBench の比較結果をどう検証したか

[資料の目次](README.md) ・ [記事本文](https://zenn.dev/aakei/articles/unity-player-benchmarks)

[Zenn の記事](https://zenn.dev/aakei/articles/unity-player-benchmarks)で紹介した実験の補足です。集計単位やビルド条件が異なる実験を区別できるように、検証したい問いごとにまとめました。

| 確認したいこと | 検証内容 |
| --- | --- |
| 記事の IL2CPP と Burst の出力を確認するには | [生成コードと実測データ](measure/results/codegen-0.2.0/README.md) |
| 判定を再生し、JSON を読むには | [Windows Mono の計測と終了コード](#保存した比較を-cli-で試す) |
| 起動を繰り返す理由 | [iPhone の A/A と 40 ペアの比較](#iphone-で何回起動すればよいか) |
| 5% の境界で誤判定しないか | [Windows で測った 16 実験の再解析](#起動順と誤判定の数) |
| 測定を続ければ精度が上がるか | [速度の変化と呼び出しコスト](#定常状態と空の呼び出し) |
| 同じソースを別の環境で測れるか | [LINQ の実測条件と生成コード](#linq-の実測条件と生成コード) |
| 同じ命令列でも時間が違うのはなぜか | [コード配置と呼び出し方](#生成された機械語が同じでも時間が違う) |
| CI に何秒かかるか | [固定ペアと予備計測の比較](#ci-の時間配分) |

## iPhone で何回起動すればよいか

iPhone 14 で同じアプリの同じ `for` ループを A と B の両方に指定し、16 ペア、計 32 起動を記録しました。この A/A で起動の中と起動をまたいだ場合のばらつきを比べました。ばらつきの指標は、中央値からの絶対偏差の中央値を元の中央値で割った割合（相対 MAD）です。

| 比較した値 | A | B |
| --- | ---: | ---: |
| 1 起動の中のバッチ時間 | 0.69% | 0.58% |
| 起動ごとの中央値 | 2.83% | 2.53% |

この場合、同じプロセスの中でたくさん測っても、大きく揺れていた起動間の観測は増えません。反復に使える時間をどこに配分するかについては、[Kalibera & Jones, Rigorous Benchmarking in Reasonable Time](https://kar.kent.ac.uk/33611/45/p63-kaliber.pdf) が参考になりました。

[熱状態と起動間の変動](measure/RESULTS.md#iphone-14-の熱状態と-aa-比較) ・ [Apple の熱状態の定義](https://developer.apple.com/documentation/foundation/processinfo/thermalstate-swift.enum/nominal) ・ [同じ32起動を使う再解析](measure/paired_gate.py)

A と B を 1 回ずつ起動して 1 ペア。A → B と B → A が半分ずつになるようにして、16 ペア、計 32 回起動しました。

この 32 起動から、組み合わせを変えて次の値を得ました。

| 同じ処理を測った記録の使い方 | B は A よりどう見えるか |
| --- | ---: |
| 前半 8 ペアの A と後半 8 ペアの B から、それぞれの中央値を取って比較 | **5.58% 遅い** |
| 後半 8 ペアの A と前半 8 ペアの B から、それぞれの中央値を取って比較 | **7.09% 速い** |
| 隣り合う A と B を組にして全 16 ペアの時間比を集計 | 0.80% 速い |

最初の 2 行は、わざと比較する時刻が偏るように値を抜き出しています。計測前後の熱状態は 32 起動すべてで `nominal` でした。それでも、取り出し方だけで「5% を超えて遅くなった」という結果が作れてしまいました。

実は 16 ペアのうち 13 ペアで B のほうが短く、B / A は 0.9920 倍。再計算した 95% 信頼区間は **0.9734〜0.9997 倍** でした。まったく同じ処理なのに、1 倍が区間から外れています。

この予備実験の後、別ビルドで `for` と `foreach` を比べました。

| 条件 | 内容 |
| --- | --- |
| 端末とビルド | iPhone 14、Unity 6000.6.11f1、IL2CPP Release / OptimizeSpeed |
| 入力 | 同じ 10 万要素の配列。各起動で SHA-256 と合計値を検証 |
| 起動順 | `for` → `foreach` が 20 ペア、逆順が 20 ペア |
| 結果 | `foreach / for` は **0.9956 倍**、95% 信頼区間は **0.9820〜1.0026 倍** |

個々のペアでは −4.54% から +4.33% まで動きました。40 ペアから推定した区間の上端は +0.26% です。この端末と入力なら、性能を理由に `foreach` を避ける必要はなさそうです。

この実験は UniBench の開発中に行いました。当時の CLI が出した区間は 0.9854〜1.0019 倍です。表には同じ記録に 0.2.0 の計算法を適用した結果を載せています。[40ペアの条件・旧版と現行の区間](measure/RESULTS.md#iphone-14-で-forloop-と-foreach-をペア比較する)

### 検出したい差と必要なペア数

この予備データから「5% を超える低速化を 80% の確率で検出したい」として必要なペア数を見積もると、10% の低速化なら 9 ペア、7% なら 43 ペア、6% なら 75 ペアになりました。境界に近い差ほど時間がかかります。

これは予備データに基づくモデル上の見積もりです。実際の 40 ペアは収集当時の方法で事前に決めました。[予備計測と検出力モデル](measure/RESULTS.md#iphone-14-の予備計測から本計測のペア数を決める)

## 起動順と誤判定の数

Windows の IL2CPP で、1 起動につき 10 バッチ測った実験があります。12 ペアなので、10 バッチ × 2 起動 × 12 ペアで 240 個の値が残ります。

同じ起動から出てきた 10 個の値は、同じプロセスで、同じコード配置のまま測っています。しかも A と B のどちらを先に起動するかは、バッチごとに選べません。

UniBench では次のように集計します。

1. 1 起動の 10 バッチから中央値を取ります。
2. 同じペアの B の中央値を A の中央値で割ります。
3. 12 個の比の対数を取り、中央値を求めてから倍率に戻します。

このため、レポートの B 列と A 列に出ている全起動の中央値を割っても、Ratio 列の値とぴったり一致するとは限りません。[ペア比較の定義](https://github.com/akeit0/UniBench/blob/v0.2.0/docs/design.md#evidence-uncertainty-and-comparisons)

A が基準、B が候補です。5% を超える低速化を回帰とします。

12 ペアなら、どの 6 ペアを AB 順にして、残りを BA 順にするか。組み合わせは 924 通りなので、全部試せそうです。

そこで、同じ実行ファイルを A と B に使った Windows IL2CPP Release の実測を 16 実験分用意しました。各ペアの先と後の時間は固定し、B に割り当てた側だけが **ちょうど 5% 遅くなる**と仮定します。ここで「5% を超えた」と判定したら誤りです。

| 何を 1 回として数えたか | 5% 超と判定するのに必要な件数 | 誤判定した割り当て |
| --- | ---: | ---: |
| A と B の同じ番号のバッチを対応させ、独立と仮定 | 72 / 120 | 352 / 14,784（2.38%） |
| 起動ペアごとに比べ、起動順は独立と仮定 | 10 / 12 | 299 / 14,784（2.02%） |
| 起動ペアごとに比べ、AB と BA が同数になる条件を反映 | 11 / 12 | 48 / 14,784（0.32%） |

UniBench 0.2.0 では最後の方法を使っています。上の 2 行は計算方法の違いを見るために用意したものです。Unity 公式や BDN の精度を測った表ではありません。

分母の 14,784 は **16 実験 × 924 通り**です。実際に 14,784 回測定したわけではないので、これだけで今後の誤判定率を 0.32% と見積もることはできません。

この計算では、前の起動が次の起動に影響せず、変更による時間の倍率が各測定枠で共通だと仮定しています。[再解析コード](measure/sampling_unit.py) ・ [16実験の生データ](https://raw.githubusercontent.com/akeit0/UniBench-article/main/measure/results/windows-chunks-aa/runs.zip)

### 12 ペア中 11 ペアという条件はどこから来たか

1 ケース、両側 95% 信頼区間、許容幅 5% の場合です。

毎回コインを投げて順番を決める計算だと、12 回とも AB 順というケースも含みます。今回の方法では AB と BA が必ず 6 回ずつになるので、そのような並びは出てきません。

実際に選べる割り当てに合わせて計算すると、時間比だけで回帰と判断するには、12 ペアのうち少なくとも 11 ペアで 1.05 倍を超える必要がありました。6 ペアだと割り当ては 20 通りで、最も極端な 1 通りだけでも 5% になり、片側 2.5% を超えてしまいます。

[割り当てを数える実装と6ペアの反例](measure/RESULTS.md#windows-の-aa-と既知の低速化)

ホスト側で分位点を求める部分には Perfolizer を使い、起動ペアの区間は上記の割り当てに合わせて計算しています。BDN 0.15.8 には Mann–Whitney 検定と許容幅を使う [BDN の比較列](https://github.com/dotnet/BenchmarkDotNet/blob/v0.15.8/src/BenchmarkDotNet/Columns/StatisticalTestColumn.cs) があります。

### 6% の低速化を検出できたか

保存した 16 実験を実際の起動順のまま、時間比と区間だけで判定すると、A/A での誤回帰は 0 件でした。B の本測定時間を一律 6% 増やして再生すると、16 件中 15 件で 5% 超の回帰を検出しました。

ただし、この古いデータは収集時に品質検査を必須にしていません。元の A/A を 0.2.0 の `compare --ci` に渡すと、16 件とも判定保留になります。

また、独立で誤判定確率が同じ実験と仮定しても、0 / 16 の両側 95% 正確信頼区間の上限は 20.6% です。上限を 5% 未満にするには、誤判定が一度も出なくても 72 実験必要です。今回はそこまでは試せていません。

[A/A・注入強度・ペア数ごとの結果](measure/RESULTS.md#windows-の-aa-と既知の低速化)

## 定常状態と空の呼び出し

UniBench のバッチ計測では呼び出し回数を校正し、ウォームアップしてから本測定に入ります。[計測プロトコル](https://github.com/akeit0/UniBench/blob/v0.2.0/docs/design.md#steady-state-protocol)

本測定に入ってからも、各起動で前半と後半のバッチ時間の中央値を比べます。A、B のどちらかで、予定した起動の過半数にわたって同じ向きに 1.10 倍を超える差が出たら保留します。

前半と後半に最低 2 バッチずつ必要なので、既定の比較では 1 起動あたり 4 バッチ以上が必要です。動作確認だけなら `run --short --batches 1` でも試せます。

本測定が 6 バッチ以上なら、最初と最後の 3 バッチの中央値が 10% を超えて動いたかも記録します。これは起動ごとの警告です。比較全体の判定には上で説明した前後半の中央値を使い、バッチ数が奇数なら中央を除きます。途中だけ遅いケースは見逃すことがあります。

ウォームアップ後の変化を調べた [Barrett らの論文](https://soft-dev.org/pubs/html/barrett_bolz-tereick_killick_mount_tratt__virtual_machine_warmup_blows_hot_and_cold_v6/) も参考にしました。複数の JIT VM についての研究なので、AOT の IL2CPP に論文の数値をそのまま当てはめることはできません。[UniBench の検査条件](https://github.com/akeit0/UniBench/blob/v0.2.0/docs/design.md#steady-state-protocol)

### 空のメソッドを呼ぶだけで何 ns かかるか

Windows Mono で 1 バッチの目標を 15 ms にして、処理本体を空にしたときの時間も測りました。この呼び出し部分を空ハーネスと呼んでいます。

| 対象 | 1 バッチの呼び出し回数 | 空ハーネスの時間 / 測定時間 |
| --- | ---: | ---: |
| 256 セルのチャンクを生成 | 131,072 回 | 約 1% |
| 定数 0 を返す | 8,388,608 回 | 約 100% |

定数を返すほうは 800 万回以上呼んでも、空の呼び出しとほとんど差がありませんでした。[2種類の長さでの実測](measure/RESULTS.md#約2-ns-の処理をどう測るか)

今回使った BDN 0.15.8 の既定ジョブでは、空メソッドの中央値を本測定から引きます。UniBench でも差し引いた値は表示しますが、**比較に使うのは呼び出しを含む時間**です。2 ns 前後の数字を 2 つ引き算した残りを、処理本体の時間として扱うのはさすがに怖かったためです。

空ハーネスの割合の中央値が 80% 以上になることが確定すると、既定の比較ではそこで止めます。定数 0 の A/A では 12 ペアのうち 7 ペア、46.1 秒で止まりました。完走していないので、12 ペアを前提とする区間は出しません。

[BDN の計測段階](https://benchmarkdotnet.org/articles/guides/how-it-works.html) ・ [ホスト側の集計方法](https://github.com/akeit0/UniBench/blob/v0.2.0/docs/design.md#package-and-process-boundaries) ・ [生データ・出力・再生手順](measure/RESULTS.md#定常化と早期終了を実機で確かめる)

## LINQ の実測条件と生成コード

表の BDN は BenchmarkDotNet 0.15.8、ForLoop は `for` での配列の走査です。

10 万個の整数の合計を `long` で返す例です。LINQ 版は `values.Sum(v => (long)v)` を呼びます。

| Windows x64、10万要素 | ForLoop（ns/要素） | LINQ / ForLoop | LINQ の割り当て（1呼び出し） |
| --- | ---: | ---: | --- |
| BDN、.NET 10 | 0.200 | 1.63倍 | 0 B |
| 公式 Performance Testing、Development Mono | 0.604 | 10.3倍 | 1件 |
| UniBench、Release Mono | 0.464 | 13.3倍 | 32 B |
| UniBench、Release IL2CPP | 0.275 | 34.3倍 | 64 B |

Unity 側は 6000.3.28f1 です。公式テストは描画ありの 1 起動で 9 サンプルの中央値、開発当時の UniBench はヘッドレスで 5 起動それぞれの中央値を取った後の中央値、BDN は平均です。割り当ての「件」と「B」も単位が違います。

Windows の Release IL2CPP では、10 万要素を一度合計するのに `for` が約 28 µs、LINQ が約 941 µs かかりました。これなら実際のゲームで何度呼んでいるか、Profiler で見てみたくなります。

[Sum のソース](measure/SumProject/Assets/SumCode/SumCode.cs) ・ [実測表とビルド条件](measure/RESULTS.md#計測方法) ・ [全6環境の表と集計方法](measure/RESULTS.md#計測方法)

Unity の Release Player の生成 C++ を追うと、配列用イテレーターを 1 つ作る `Select` を経由してから `Sum` が消費していました。.NET 10.0.14 の同じオーバーロードは、列挙ループの中で変換と加算を行います。整数配列を直接足す `values.Sum()` はまた別の処理です。

[生成コードの追跡と計算](measure/RESULTS.md#整数を-long-に変換して足す-linq-の経路) ・ [.NET 10.0.14 の Sum 実装](https://github.com/dotnet/runtime/blob/v10.0.14/src/libraries/System.Linq/src/System/Linq/Sum.cs)

BDN 0.15.8 側では `[GlobalSetup]` で配列を用意し、`[Params]` で長さを変え、`[MemoryDiagnoser]` を使いました。Unity で実行されるものは、Mono、IL2CPP の変換とリンク、Burst でそれぞれ変わります。ゲームに入れるときの判断には、その Player での値が欲しくなります。

[BDN の計測手順](https://benchmarkdotnet.org/articles/guides/how-it-works.html) ・ [使用した BDN ベンチマーク](measure/BdnSum/Program.cs) ・ [BDN の Unity 対応に関する議論](https://github.com/dotnet/BenchmarkDotNet/issues/1860)

### 測った環境が違うと for と foreach の比はどうなるか

| Unity 6000.3.28f1、Mono、10 万要素 | `for` | `foreach` | `foreach / for` |
| --- | ---: | ---: | ---: |
| 公式テストの Development Player | 60.41 µs | 46.12 µs | **0.76 倍** |
| UniBench の Release Player で順に測定 | 約 46.4 µs | 約 47.0 µs | **1.01 倍** |

どちらも配列 1 個を合計する時間です。Release の行は開発中に順番に測った記録で、記事で再生した 0.2.0 の 12 ペアとは別の実験です。ビルド設定、描画の有無、呼び出し方、起動数が異なるので、差の原因を一つに絞ることはできません。

[テストコード](measure/SumProject/Assets/PerfTests/SumPerfTests.cs) ・ [9サンプルの実データ](measure/results/ptf-player-mono-PerformanceTestResults.json) ・ [二つの Player での実測](measure/RESULTS.md#計測方法)

## 生成された機械語が同じでも時間が違う

Windows IL2CPP で 1,000 要素の `for` を測ると、公式テストの Development Player が 0.274 ns/要素、UniBench の Release Player が 0.326 ns/要素でした。Release のほうが遅いです。

逆アセンブルしてみると、肝心のループは **26 バイトすべて同じ**でした。さらに各ビルドの中で `for` と `foreach` は同じアドレスを指していました。リンカーが同じコードを 1 つにまとめていたためです。[シンボルと命令列の照合](measure/RESULTS.md#調査-il2cpp-で-dev-プレイヤーのほうが速かった原因)

そこで同じ機械語を違うアドレスに配置し、P コアに固定して呼んでみました。10 万要素ではループ先頭のアドレスを 64 で割った余りが 0 なら 0.2639 ns/要素、48 なら 0.2756 ns/要素でした。1,000 要素の差は配置だけでは説明しきれず、呼び出し方でも時間が変わりました。

固定した Player で計測回数を増やせば、そのビルドの差は詳しく分かります。**ビルドし直しても効く最適化か**を調べるには、ビルド自体も繰り返す必要があります。

### 呼び出し方を変えた実験と関連資料

1,000 要素のとき、実際の DLL のデリゲート経由で呼ぶと 0.3253 ns/要素でした。末尾ジャンプを使った別の実験でも、配置によって差が変わりました。

| ループ先頭のアドレスを 64 で割った余り | 直接呼び出し | ジャンプ経由 |
| ---: | ---: | ---: |
| 0 | 0.2719 ns/要素 | 0.2720 ns/要素 |
| 48 | 0.2861 ns/要素 | 0.3022 ns/要素 |

[4配置の対照実験](measure/align/stub.txt) ・ [配置実験のコード](measure/align/align.c) ・ [呼び出し経路の対照実験](measure/align/chain.c)

Apple M4 の IL2CPP では 2 実装が別アドレスにあり、10 万要素で 0.071 と 0.070 ns/要素でした。こちらでは配置だけを変える実験はしていません。UniBench の `pilot --rebuild-pair` で再ビルド間の観測幅を確認できますが、配置の影響だけを分離する仕組みはありません。

[Apple M4 の逆アセンブル](measure/results/sum-macos-arm64/codegen.md)

リンク順で最適化の優劣が変わった例や、実行中に配置を変える研究もあります。BDN でも、空の `[GlobalSetup]` を追加しただけで値が動いた例が報告されています。

[Mytkowicz らのリンク順の実験、図2](https://john.cs.olemiss.edu/~hcc/researchMethods/notes/localcopy/mytkowicz-wrong-data.pdf) ・ [Stabilizer の論文](https://people.cs.umass.edu/~emery/pubs/stabilizer-asplos13-draft.pdf)

[BDN の再現例 #2366](https://github.com/dotnet/BenchmarkDotNet/issues/2366) ・ [0.15.8 の計測ループ](https://github.com/dotnet/BenchmarkDotNet/blob/v0.15.8/src/BenchmarkDotNet/Engines/Engine.cs)

## CI の時間配分

ビルドにも時間がかかります。Apple M4 で小さな Sum プロジェクトをキャッシュなしでビルドし、ケース一覧を取得するまでに Mono で 60.8 秒、IL2CPP で 112.0 秒かかりました。

UniBench では作業用コピーでベンチマークを有効にし、次回から Library を再利用します。CI では先にビルドした Player を測定中に何度も使えます。iOS の場合は Mac と Xcode で署名・インストールまで済ませておき、CLI で起動と結果の回収を行います。

[ビルド時間の内訳](measure/RESULTS.md#macos-での初回ビルド時間) ・ [実機への配置と測定](https://github.com/akeit0/UniBench/blob/v0.2.0/docs/build.md#run-on-a-physical-ios-device)

### 110 秒の予算でどれだけ測れるか

Windows Mono のチャンク生成を、条件ごとに 3 実験ずつ測りました。検出件数は、保存した時間に一律 7% の低速化を加えて確認したものです。

| 方法 | 所要時間の中央値 | 5% 超の回帰を検出 |
| --- | ---: | ---: |
| 通常の 12 ペア | 75.0 秒 | 3 / 3 |
| 短い 12 ペア | 60.3 秒 | 2 / 3 |
| 毎回予備計測してから回数を決める | 予備計測に 36.8 秒 | 3 回とも本計測に入れず |

計画を保存して再利用した別の実験では、15 ペアの本計測を 91.4 秒で完了できました。この環境で 110 秒に収めるなら、私なら通常の 12 ペアを選びます。

[長さ・保留率・検出率を比較した全条件](measure/RESULTS.md#同じ110秒で実行の長さを選ぶ)

参考にした BDN の `ShortRun` は 0.15.8 で 1 起動、ウォームアップ 3 反復、本測定 3 反復です。[BDN 0.15.8 の固定プリセット](https://github.com/dotnet/BenchmarkDotNet/blob/v0.15.8/src/BenchmarkDotNet/Jobs/RunMode.cs) ・ [BDN の Job 設定](https://benchmarkdotnet.org/articles/configs/jobs.html)

## 保存した比較を CLI で試す

記事の冒頭の例は IL2CPP の短い動作確認です。こちらは別途、Windows Mono で `for`（A）と `foreach`（B）を比べたときの記録です。許容する低速化の例として 5% を使います。

Windows の Mono で、同じ Release Player を 12 ペア、計 24 回起動しました。どちらかが毎回先にならないように、AB 順と BA 順を 6 ペアずつ用意してランダムに並べています。

この結果は Unity を起動せずに試せます。[0.2.0 の CLI](https://github.com/akeit0/UniBench/blob/v0.2.0/docs/build.md#install-the-cli-from-a-release) をインストールし、[Windows Mono の12ペア（ZIP、約27 KB）](https://raw.githubusercontent.com/akeit0/UniBench-article/main/measure/results/windows-sum-0.2.0.zip) を展開します。`baseline` と `candidate` が見えるディレクトリで次のコマンドを実行してみてください。

```sh
unibench compare baseline/run.json candidate/run.json --ci --timeline
```

結果のうち、まず見るのはこの部分です。

| 時間比（B / A） | 95% 信頼区間 | 判定 | 終了コード |
| ---: | ---: | --- | ---: |
| 0.9970 倍 | 0.9829〜1.0258 倍 | `no-regression` | 0 |

B にかかる時間が A より 5% 長ければ、B / A は 1.05 倍です。測定の品質検査を通ったら、**95% 信頼区間と 1.05 の位置関係**で判定します。

- 区間の上端が 1.05 以下なら、許容範囲内
- 区間の下端が 1.05 を超えていれば、回帰
- 区間が 1.05 をまたいだら、判定を保留

上端は 1.0258 倍で、等速を表す 1 倍も区間に入っています。

面白いのは、`--timeline` で最後の 12 ペア目だけを見ると、`foreach` が **3.49% 遅い**ことです。区間の上端を超えています。

この区間で推定しているのは、各ペアに共通すると仮定した時間の倍率です。個々の起動では、これより大きくぶれることがあります。

前の起動が次の起動に影響しないことも仮定しています。[起動順を考慮した区間の計算と、誤判定を数えた実験](#起動順と誤判定の数)

### マシン情報と起動回数

同じ 2 ファイルを `--format md` で比較すると、両側で一致した条件が表示されます。

| 項目 | 今回の条件 |
| --- | --- |
| CPU | Intel Core i7-13700F、コアの固定なし |
| Unity | 6000.3.28f1、Windows x64、Mono、Release |
| 実行条件 | ヘッドレス、Job Worker 23 |
| 計測量 | 12 ペア、計 24 起動、各起動 20 バッチ |

[このサンプルの収集条件](measure/RESULTS.md#windows-mono-で-020-のサンプルを再生する)

### CI で受け取れる終了コード

回帰を CI で検出する場合は **`--ci` を付けます**。省略すると、比較が正常に完了すれば回帰が見つかっても終了コードは 0 です。

| `compare --ci` の終了コード | 5% を許容したときの意味 |
| ---: | --- |
| 0 | 品質検査を通り、区間の上端が 1.05 以下。`no-regression` または `improvement` |
| 1 | ビルド条件の不一致や起動失敗などで比較できなかった |
| 2 | 品質検査を通り、区間の下端が 1.05 を超えた。`regression` |
| 3 | 区間が境界をまたいだ、品質検査に通らなかった、予備計測しかないなどの理由で判定を保留した |
| 130 | Ctrl+C による中断 |

後から調べ直せるように、CI の成果物には `run.json.trials/` を含む比較ディレクトリ全体を残します。再生時は Unity を起動しないので、別の人も同じ測定から判断の根拠をたどれます。

### 測定中の変動で判定を保留する例

Windows Mono で同じチャンク生成処理を A と B の両方に指定し、保存した B の時間だけを書き換えました。1 起動 20 バッチ、計 12 ペアです。

| 保存データに加えた変更 | 時間比 | 95% 信頼区間 | UniBench の判定 |
| --- | ---: | --- | --- |
| 変更なし（A/A） | 0.9989 | 0.9976〜1.0003 | `no-regression` |
| B の全バッチを 7% 長くする | 1.0689 | 1.0674〜1.0703 | `regression` |
| B の各起動で前半 10 バッチだけ 20% 長くする | 1.1027 | 1.0976〜1.1086 | `inconclusive` |

いちばん差が大きい最後の行で、判定を保留しています。

最後の行では、各起動の前半だけ遅くしたので、前半と後半の差が毎回同じ向きに出ます。UniBench はこの状態で定常時の速度を判断するのをやめ、`inconclusive` を返します。

実装を変えて遅くした実験ではないので、GC の発生や呼び出し回数の変化までは再現していません。[二つの差を注入する再生スクリプト](measure/quality_replay.py) ・ [定常化と早期終了](measure/RESULTS.md#定常化と早期終了を実機で確かめる)

### JSON を人や AI が読むときの確認項目

`for` と `foreach` を比較した Windows Mono の ZIP なら、展開先で次のように実行します。

```sh
unibench compare baseline/run.json candidate/run.json --ci --format json
```

出力から一部の項目を抜き出しました。

```json
{
  "type": "comparison",
  "schema": 14,
  "cases": {
    "baseline": "Sum.ForLoop(Length=100000)",
    "candidate": "Sum.Foreach(Length=100000)"
  },
  "gate": {
    "thresholdPercent": 5,
    "confidence": 0.95,
    "familySize": 1,
    "allowChange": "",
    "checkMeasurementQuality": true
  },
  "effectRatio": 0.9970401044728806,
  "interval": {
    "lower": 0.9829032605008645,
    "upper": 1.025796935042513,
    "lowerRank": 2,
    "coverage": 0.9848484848484849,
    "method": "balanced-order-sign"
  },
  "verdict": "no-regression",
  "reason": "The interval's upper bound is at or below the practical slowdown threshold."
}
```

`effectRatio` は **candidate の時間 / baseline の時間** です。1 より大きいほど候補側に時間がかかっています。`gate.thresholdPercent` の 5 はパーセント、`interval.upper` の 1.0258… は倍率です。

倍率だけを渡すと、先ほどの「前半だけ 20% 遅くした」ケースも、単に「10% 遅くなった」と読めてしまいます。実際の出力には上の抜粋以外にも情報があるので、次の項目を一緒に確認します。

- 何を比べたか。`cases` と両側の `conditions` で入力、Unity の版、バックエンド、CPU などを確認します。
- どう判定したか。`verdict` と `reason` を読みます。`interval` が空なら、時間比だけで判定を補いません。
- 測定中に何が起きたか。両側の `warnings` と `stability` を確認します。起動順による偏りなど、警告が出ても判定が変わらない項目があります。

既存のレポートを使いたい場合は、単体の本計測を `report --format unity` で出力できます。.NET のベンチマークであれば、[.NET の ResultsComparer](https://github.com/dotnet/performance/blob/main/src/tools/ResultsComparer/README.md) で BDN の保存済み JSON を比較する方法もあります。

[CLI の比較・共有手順](https://github.com/akeit0/UniBench/blob/v0.2.0/docs/comparisons.md) ・ [公式レポートへの読み込み検証](measure/RESULTS.md#unity-の-performance-test-report-で標本を読み込む)

## 保存データを再計算する

[記事資料のリポジトリ](https://github.com/akeit0/UniBench-article) をダウンロードして、ルートで実行します。最初の 2 つは Python 3.10 以降の標準ライブラリと同梱データだけで動きます。最後の 1 つには UniBench CLI 0.2.0 も必要です。

```sh
# Windows IL2CPP の 16 実験で起動順の割り当てを数える
python measure/sampling_unit.py

# iPhone の 16 ペアと 40 ペアの区間、Windows の回帰検出件数を再計算する
python measure/paired_gate.py

# Windows Mono の A/A、全体を 7% 遅くした場合、前半だけ 20% 遅くした場合を再生する
python measure/quality_replay.py --cli unibench
```

掲載した実測には開発中の複数の版を使いました。古い iPhone の保存形式は専用のスクリプトで読んでいます。

[0.2.0 の導入手順](https://github.com/akeit0/UniBench/blob/v0.2.0/README.md) ・ [データ別の実験記録](measure/RESULTS.md)
