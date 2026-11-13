# RH2: C 実装と Lean 定義の差分テスト

作業日: 2026-11-14

## 範囲

- `dev` の `cd2bce4b146b9909b05e7fe248e9f8c809e86c22` から `review/RH2` を作成。
- 未取り込みの `review/RH1` は維持し、このブランチへ混在させない。
- 本番 C ソース、Lean の数学的定義、C ABI、既存テストの期待値は変更しない。
- push、PR、dev への取り込み、公開は行わない。

## 追加内容

`tests/native_lean/Reference.lean` を独立した `rh2_reference` 実行ファイルに
ビルドし、固定入力集合に対して既存の Lean 定義を実行して期待値を生成する。
Python はその後で本番 C ソースからビルドした共有
ライブラリを読み込み、同一入力の結果を比較する。期待値のハードコード、
数値評価での `*Extern` 呼び出し、チェックイン済みの生成 C コードによる
自己比較は行わない。

FFI オブジェクトに残る未使用の C ラッパーは `reference_guard.c` にリンクする。
このテスト専用コードは数値を返さず、専用の終了コード 97 で停止する。
別プロセスで意図的に呼び出して、その停止を確認してから通常の参照評価を行う。
ガードは Lean 付属の `leanc` でコンパイルし、CMake のテストビルド時に参照用
実行ファイルだけを再リンクする。本番 C ライブラリを参照側へリンクしない。

対象はエネルギー、素数判定、位相、剰余、位相差、周期推定、詳細取得、
エネルギーバッチ、位相マップ、安定点検索の全 10 API。
0・1、平方数、固定シードの入力、全 24 × 24 剰余対、符号幅の境界、
`UINT64_MAX` 周辺、空配列、重複、順序、検索容量とバッファ境界を含める。
エネルギー・素数判定は Lean の列挙コストを考慮して 10,000 以下とする。
固定入力は計 1,220 ケース（scalar 318、phase 65、difference 706、batch 6、
map 7、search 118）。配列・検索の各ケースには複数要素の比較を含む。

同じ C ソースの入力 4 のエネルギーだけを誤らせたテスト専用ライブラリも
ビルドする。同じ比較器がその数値差を検出しなければテスト全体を失敗にする。
DLL のロード失敗や無関係の例外は、誤実装の検出成功として扱わない。

CMake の `AIKERNEL_RH_BUILD_DIFFERENTIAL_TESTS` は既定で OFF。
通常のネイティブビルドの依存関係を変えず、有効時だけ Python / Lake による
CTest を追加する。実行手順と API ごとの参照定義は
[テスト README](../../tests/native_lean/README.md) に記載。

リポジトリ直下の `.github/workflows/native_lean_differential.yml` で
dev への push / PR と手動実行を対象に、Windows / Ubuntu の両方で
Lean build、C build、差分比較、誤実装検出を実行する。
RH1 の Lean 全ソース検証ワークフローとは別ファイルにしている。

## 検証結果

ローカル環境: Windows x64、MSVC 19.51.36260.0、CMake 4.3.1-msvc1。
CTest が選択した Python は 3.13。Lean は `leanprover/lean4:v4.31.0-rc1`、
mathlib は manifest の `e2f17b849ee8626b60b9935a52163eb1de34f392`。

| 検証 | 結果 |
|---|---|
| `cd lean; lake build` | 成功、5,892 jobs |
| `lake build +ILA.Primegenerator.FFI:olean` | 成功、2,952 jobs |
| CMake / MSVC Release ビルド | 本番 DLL と誤実装検出用 DLL ともに成功。新規の通常構成（テスト OFF）でもビルド成功 |
| CMake から独立 Lean 参照をビルド | 成功、5,892 jobs。停止ガードを `leanc` でコンパイルしてリンク |
| CTest 差分比較と誤実装検出 | 1 / 1 成功、約 4.9 秒。1,220 ケースすべて一致 |
| 参照側の C ABI 停止ガード | 意図した呼び出しが終了コード 97 で停止。通常の参照実行は成功 |
| C 誤実装の検出 | 入力 4 で C = 2 / Lean = 1 の差を正確に検出 |
| C# SmokeTest の `dotnet build -c Release` | 成功、警告 0 / エラー 0 |
| 同プロジェクトの `dotnet test -c Release --no-build` | 終了コード 0。ただしテスト SDK を持たない実行プロジェクトなのでテスト件数には数えない |
| C# 既存スモークプログラムを本番 DLL で実行 | 終了コード 0。1..1000 の直接バッチと分割バッチの比較は True |
| actionlint 1.7.12 / `git diff --check` | 成功 |

数値同値性の合否判定は今回の CTest が担う。C# スモークプログラムの表示だけを
差分テストの成功とは数えない。実行ログと共有入力・Lean 出力はローカルの
`D:\AIKernel\.codex_tmp\review-rh2-20261114` 以下に保存する。

初回は依存モジュールのビルド後、Lean 参照実行が個別の 600 秒上限に達した。
数値不一致ではなく `subprocess.TimeoutExpired` による失敗である。
起動プロセスだけの制限を廃止し、子プロセスを含む CTest 全体の 30 分上限に
統一した。参照プログラムの import を必要な JSON 導出モジュールに絞り、
Lean のワーカーを 1 つにして進捗出力を追加したが、インタープリター方式は
30 分でも数値評価の開始に到達しなかった。そのため Lake のオプトイン実行
ファイル `rh2_reference` を追加し、コンパイルしてから実行する方式に変更した。
本番の `defaultTargets`、入力集合、比較条件は維持する。
最終的に CMake の統合ビルド、既定の `lake build`、CTest はすべて成功した。
最終ログは `integrated-build-verified.log`、`default-lake-final.log`、
`ctest-compiled.log`。コンパイル済み参照への変更後は、参照側の停止検証と
C 側の誤実装検出を含む CTest 全体が 4.88 秒で終了した。

## 制限と後続作業

- 有限個の入力による回帰検証であり、uint64 全域の同値性の証明ではない。
- 詳細取得の剰余は既存契約どおり modulo 12、単独の剰余 API は modulo 24。
- `estimate_period` / `FFI.estimatePeriodU64` は現状どちらも定数 24。
  一致は一般的な周期推定の正しさを意味せず、説明の整理は RH3 に残す。
- 今回のローカル実行環境は Windows x64。Ubuntu の実行結果は、取り込み後の
  CI で確認する。CI の実行やパッケージ公開は行っていない。
- RH1 と RH2 の dev への取り込みは人間のレビュー後に行う。RH1 の既知の
  Provider import 修正は RH1 ブランチにあり、RH2 から再実装していない。
