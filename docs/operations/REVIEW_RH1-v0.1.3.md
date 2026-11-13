# RH1: Lean CI の配置と証明の検証

作業日: 2026-11-14。レビュー項目名の v0.1.3 は AIKernel 全体の基準を指し、
RH のリリース番号を変更するものではない。

## 基準と変更範囲

- `dev`: `cd2bce4b146b9909b05e7fe248e9f8c809e86c22`。
- 作業開始時は変更のない `review/G2`。このブランチは保持し、`dev` から
  `review/RH1` を作成した。`dev` に `[RH1]` の履歴はなかった。
- `lean/lean-toolchain`: `leanprover/lean4:v4.31.0-rc1`。
- mathlib: `e2f17b849ee8626b60b9935a52163eb1de34f392`。マニフェストと版は変更しない。
- 証明・数学的定義・C 実装・公開 C# 契約は変更しない。

## 実装

`lean/.github/workflows/lean_action_ci.yml` をリポジトリ直下の
`.github/workflows/lean_action_ci.yml` に移し、`dev` への push / PR と手動実行を設定。
`leanprover/lean-action` の `lake-package-directory: lean` を明示して `lake build` を実行する。

`scripts/check_lean_proofs.py` は Git に追跡される、または未追跡かつ非 ignore の
`lean/` 内の Lean ソースを列挙する。依存パッケージやビルド成果物を除き、現在の
13 モジュールを明示的にビルドする。`Main` が import しないファイルも対象とし、
追加したソースが既定ターゲットから漏れても検査から漏れないようにする。

各ソースを `scripts/check_lean_proofs.lean` で再度 elaboration し、Lean の
`hasSorry` 診断をエラーへ昇格させる。さらに、そのファイルが定義した宣言を
`Environment.checked` から取得し、`axiomInfo` を拒否する。
宣言の型と本体にある `sorryAx` も調べ、`#guard_msgs` が警告を消費していても
未証明の定理・定義が環境に残る場合は拒否する。
コメントを正規表現で削る方式ではなく、Lean 自身の構文解析・宣言情報を使用する。
ビルド・import・elaboration の失敗も終了コードに反映し、失敗ファイルの除外は行わない。

対象はプロジェクトのソースである。依存する Lean / mathlib の基礎公理は許容する。
外部 C 関数の `@[extern] opaque` は独自公理として扱わないが、その C 実装の
正しさを証明するものではない。依存パッケージ自体の独立した証明監査も本項目の範囲外。

## 追加した回帰テスト

`scripts/tests/test_lean_proof_guard.py` が実際の検査スクリプトを起動する。

- 受理: 証明済み定理、コメント・通常文字列・raw 文字列、Lean の基礎公理を使う定理、外部 C 関数宣言。
- 拒否: 未使用の公理、private / namespace 内の公理、マクロ生成の公理。
- 拒否: term / tactic の `sorry`、`admit`、無名の `example`、`sorryAx` 直接使用、マクロ生成の `sorry`。
- 拒否: `warningAsError false` を設定した場合の未証明定理、型が合わない証明。
- 拒否: `#guard_msgs (drop warning)` によって警告を抑制した未証明定理。

## 検証結果

検証ログ: `D:/AIKernel/.codex_tmp/review-rh1-20261114/`。

| 検証 | 結果 |
|---|---|
| 変更前の `cd lean; lake build` | 成功、5,892 ジョブ |
| `actionlint` 1.7.12 によるルート workflow の検証 | 成功、終了コード 0（shellcheck / pyflakes は無効） |
| `python -B -m unittest discover -s scripts/tests -v` | 最終 16 件すべて成功、478.392 秒 |
| 全 13 モジュールのビルド・検査 | ビルド失敗、終了コード 1。既存の import 不整合 2 ファイルと、その import 対象が失敗。全ソースの再 elaboration は実行前に停止 |
| 実際の `ILA.Primegenerator.Theorems` を最終版の検査スクリプトで検査 | 成功、終了コード 0 |
| C# SmokeTest プロジェクトの Release build（Native への参照を含む） | 成功、警告 0 / エラー 0 |
| 同プロジェクトの `dotnet test -c Release --no-build` | 終了コード 0。テスト SDK を持たない実行ファイルのため、テストケースの実行数としては数えない |

GitHub Actions の実行結果ではなく、Windows 上でのローカル検証である。
push / PR は行っていないため、Ubuntu の実行結果は未測定。
NET / Core / Providers / Cuda13.0 / Control / Tools / Wasm / Demo / Doom の
`.csproj` / `.props` / `.targets` から RH への参照は見つからなかった。
RH の C# ラッパーとその参照元を検証対象とした。C の差分試験は RH2 の対象。

## 新たに確認した既存の問題と取り込み条件

次の 2 ファイルは `Mathlib.LinearAlgebra.LinearIndependent` を import するが、
固定中の mathlib に対応する `Mathlib/LinearAlgebra/LinearIndependent.lean` が存在しない。

- `lean/ILA/Provider/Provider.lean`
- `lean/ILA/Primegenerator/Provider.lean`

通常のビルドでは未到達だった `FFI` / `Theorems` / `Dynamic` は、今回の明示的な
モジュールビルドに成功した。失敗は上記 2 モジュールと不足する import 対象に限定された。

既定の `lake build` は `Main` から到達するモジュールのみをビルドするため、
S0 と今回の基準ビルドでは検出されなかった。全ソースを対象にした検証で顕在化した
既存の不整合であり、RH1 では import の書き換えや検査対象の除外をしていない。
このままでは新しい CI の全ソース検査は成功しない。取り込み前に別項目として
依存の整合を修正し、全ソース検査が成功することを確認する必要がある。

RH1 の CI 配置と検査機構は実装したが、全体検証の合格条件は未達である。
人間がこの新規発見の問題の修正範囲を判断した後、別項目で対応する。
レビュー計画上の次項目は RH2。`dev` への取り込み・push・PR・公開は行わない。

## 参照

- [Lean Action の入力と実行処理](https://github.com/leanprover/lean-action/blob/v1/action.yml)
- [Lean の証明検証](https://lean-lang.org/doc/reference/latest/ValidatingProofs/)
- [Lake のモジュールとビルドターゲット](https://lean-lang.org/doc/reference/latest/Build-Tools-and-Distribution/Lake/)
