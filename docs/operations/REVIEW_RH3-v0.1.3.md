# RH3: README とコードの整合

作成日: 2026-11-16

- 対象: AIKernel.RH
- 作業ブランチ: `review/RH3`
- 分岐元: `dev` (`cd2bce4b146b9909b05e7fe248e9f8c809e86c22`)
- 状態: 実装・対象範囲の検証完了、レビュー待ち

## 変更内容

素数性の基準を Mathlib の `Nat.Prime` に統一した。
`ILA.Primegenerator.isPrime` は互換名として残し、`generates` もこの定義を参照する。
旧条件 `n > 1 ∧ ∀ m, 1 < m → m < n → n % m ≠ 0` との同値性を、
全自然数について `isPrime_iff_no_nontrivial_divisors` で証明した。
既存の定理の命題と、生成器に依存しない `generates` の意味は変えていない。

定義の本体を直接展開する外部の Lean 証明は、旧条件を取り出す箇所で
`rw [isPrime_iff_no_nontrivial_divisors n]` などの書換えが必要になる場合がある。
既存名と数学的意味の維持は、定義展開に依存する証明の無変更互換性を保証しない。

`FFI.estimatePeriodU64`、C の `estimate_period`、C# の `EstimatePeriod` は、
入力を無視して固定値 `24` を返す仮実装であると README、ABI 文書、各宣言のコメントに明記した。
公開名、引数、戻り値および実際の計算は維持した。

README は実在する Lean 定義、C ライブラリ、C# ラッパーとコンソールスモークに合わせた。
可視化、位相遷移シミュレーター、C# の `IUniformPhaseProvider` 実装・注入テストを
実装済みとして扱う記述を修正した。現在の約数モデルと研究上の prime-wave 仕様を区別し、
ビルド手順、実装範囲、ディレクトリ構成を更新した。公開論文と過去の研究ノートは変更していない。

## 追加した検証

[`lean/ReviewTests/RH3.lean`](../../lean/ReviewTests/RH3.lean) に 16 件の回帰証明を追加し、
`ReviewTests` を `lake build` の既定対象に含めた。既存テストの期待値は変更していない。

- `isPrime` と `generates` が旧条件と全自然数で同値であること。
- 安定固定点の同値定理と反復の収束定理が `Nat.Prime` に接続すること。
- `0`、`1`、`2`、`3`、`49`、`97`、`561` の素数判定。
- エネルギーが `0` でも `0` と `1` は安定固定点にならないこと。
- `PG1224` が `2` と `3` を含み、`PG12` / `PG24` の実装と仕様上の
  `generates` を混同しないこと。
- 任意の `UInt64` に対して `estimatePeriodU64` が `24` を返すこと。

テストモジュールは `warningAsError` を有効にしている。`sorry` や独自の公理は追加していない。

## 検証結果

Windows x64 で実施。Lean は `lean/lean-toolchain` の `v4.31.0-rc1`、
Mathlib は既存の `lean/lake-manifest.json` を使用し、版は変更していない。

| 検証 | 結果 |
|---|---|
| 変更前の `lake build` | 成功、5,892 jobs |
| 変更後の `lake build` | 成功、5,897 jobs。16 件の回帰証明と依存する既存証明を含む |
| `lake exe primegenerator` | 成功。位相 `some pm`、`Energy(12) = 4`、`localField(10,2) = 9` |
| CMake configure / Release build | 成功。Visual Studio 18 2026、MSVC 19.51.36260.0、x64 |
| C# SmokeTest プロジェクトの `dotnet build -c Release` | 成功、警告 0 / エラー 0 |
| 同プロジェクトの `dotnet test -c Release --no-build` | 終了コード 0。ただし Test SDK のテストケースはない |
| ビルドした DLL を渡した `dotnet run --no-build` | 成功。1..1000 の直接・分割バッチ一致は `True`、`period(9973) = 24` |
| 更新した 4 文書のローカル Markdown リンク | 11 件すべて存在 |
| `git diff --check` | 成功 |

ローカルの検証ログと C ビルド出力は
`D:\AIKernel\.codex_tmp\review-rh3-20261116` に保存した。
Linux / macOS での実行は未検証。C# のコンソール出力を単体テスト成功件数として数えていない。

## 既存の失敗と範囲

`dev` には次の 2 ファイルの import 不整合が残っており、個別の `lake env lean` は失敗する。

- `lean/ILA/Provider/Provider.lean`
- `lean/ILA/Primegenerator/Provider.lean`

いずれも `Mathlib.LinearAlgebra.LinearIndependent` の `.olean` が存在しないことが理由。
既存の `review/RH1` で修正済みだが、まだ `dev` に取り込まれていない。
RH3 ではその修正を重複させず、既存の失敗として記録する。
通常の `lake build` の成功は、未参照ファイルを含む全ソースの成功を意味しない。

RH2 の C / Lean 差分テストも `review/RH2` にあり、`dev` には未統合である。
今回そのテストを実施したとは扱わない。C 実装は変更しておらず、Lean の素数性の意味の保存を
全自然数に対する証明で確認した。

## レビューと次の作業

人間が RH1、RH2、RH3 をレビューして `dev` へ取り込む。
RH2 と RH3 はともに `lean/lakefile.toml` を更新するため、統合時は双方の検証対象を残す。
その後、RH1 の全ソース検証と RH2 の差分テストを含めて再検証する。
その他のレビュー項目は依存する修正の `dev` への取り込みと承認状況を確認して選ぶ。

この作業で新たに確定した範囲外の不具合はない。
`dev` への取り込み、push、PR、タグ作成、パッケージ公開は行わない。
