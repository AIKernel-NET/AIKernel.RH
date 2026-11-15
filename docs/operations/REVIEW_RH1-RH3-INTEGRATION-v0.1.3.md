# RH1〜RH3: dev 統合前の競合確認と全体検証

作業日: 2026-11-16

統合検証用ブランチは `review/RH1-RH3-integration`。
`dev` および元の `review/RH1` / `review/RH2` / `review/RH3` は変更しない。
Windows 上の統合検証はすべて成功した。人間がレビューして `dev` への取り込みを行う。

## 確認した履歴と変更内容

| 参照 | 検証開始時のコミット | 内容 |
|---|---|---|
| `dev` | `cd2bce4b146b9909b05e7fe248e9f8c809e86c22` | 3 ブランチ共通の分岐元 |
| `review/RH1` | `c738ca3e621dbe2f45f1d65adf8a84d6878829f2` | ルート CI、全 Lean ソースの証明検査、Provider 2 ファイルの import 修正 |
| `review/RH2` | `f47e29c3a11440fa28d5f2951c4f2acdc68d15f4` | 独立 Lean 参照と C の差分テスト、誤実装検出、Windows / Ubuntu CI |
| `review/RH3` | `17eccd6fc023eabfca80f7fa81ceaa32b60eff59` | `Nat.Prime` への統一、16 件の回帰証明、仮実装と README の整合 |

RH1 は CI 追加の `86f96e2` と import 修正の `c738ca3` の両方を含めた。
統合用ブランチを上記 `dev` から作り、RH1 → RH2 → RH3 の順にマージした。
元コミットを保持し、取り込み済みの祖先として検査できる履歴にしている。

ソースを組み合わせたマージコミットは `1999de1`。
それ以降の変更は統合状態に合わせた README と本検証記録のみであり、
本番 C 実装、公開 C/C# API、Lean の命題、既存テストの期待値には追加変更を加えていない。

## 競合と解決内容

RH1 と RH2 のマージに競合はなく、RH3 の取り込み時に 2 ファイルが競合した。

| ファイル | 競合した内容 | 解決 |
|---|---|---|
| `lean/README.md` | RH1 の証明検査手順と RH3 の実装・互換性説明 | 両方を保持し、RH2 の差分テスト手順への導線も追加 |
| `lean/lakefile.toml` | RH2 の `rh2_reference` と RH3 の `ReviewTests` の追加 | 両ターゲットを保持。既定は `primegenerator` と `ReviewTests`、`rh2_reference` は CMake から明示ビルド |

個別 CI ファイル間に競合はない。ルートの Lean CI と C/Lean 差分 CI を両方保持し、
旧 `lean/.github/workflows/lean_action_ci.yml` の削除も保持した。
競合した 2 ファイルと統合に伴って説明を更新した 2 文書を除く 24 パスについて、
元ブランチの内容・削除状態が維持されていることを改行差を除いて照合した。

競合マーカーからの解決差分は、ログディレクトリの `conflict-resolution.diff`
（`git show --remerge-diff 1999de1`）にも保存した。

ルート README に両検証の案内を追加し、差分テスト README の
「RH3 は別途」という説明を統合状態に合わせた。各 RH の過去の検証記録は履歴として残す。

## 検証環境と結果

- Windows x64、CMake 4.3.1-msvc1、Visual Studio 18 2026 / MSVC 19.51.36260.0。
- Lean: `leanprover/lean4:v4.31.0-rc1`。
- Mathlib: `e2f17b849ee8626b60b9935a52163eb1de34f392`。toolchain / manifest は変更なし。
- 証明検査器の実行は Python 3.13、CMake が選択した CTest の Python は 3.12。
- ログ・ビルド成果物: `D:\AIKernel\.codex_tmp\review-rh-integration-20261116`。

| 検証 | 結果 | ログ |
|---|---|---|
| 既定の `lake build` | 成功、5,897 jobs。RH3 の回帰証明 16 件を含む | `lake-build.log` |
| `scripts/check_lean_proofs.py` | 全 14 モジュールのビルド（2,959 jobs）と未証明宣言の検査がすべて成功 | `proof-guard.log` |
| 証明検査器の回帰テスト | 既存 16 件すべて成功、332.280 秒。期待値・検査条件の変更なし | `proof-guard-tests.log` |
| `tests/native_lean/Reference.lean` の追加証明検査 | 成功。`lean/` の列挙範囲外も明示検査 | `reference-proof-guard.log` |
| CMake configure / Release build | 本番 DLL、誤実装 DLL、独立 Lean 参照のビルド成功 | `native-configure.log` / `native-build.log` |
| CTest | 1 / 1 成功、0.67 秒。共有入力 1,220 ケースすべて一致 | `ctest.log` |
| CTest の検出能力 | 参照側 C 呼出しを終了コード 97 で拒否。入力 4 の誤実装を C=2 / Lean=1 として検出 | `ctest.log` |
| C# Release build | 成功、警告 0 / エラー 0 | `dotnet-build.log` |
| C# `dotnet test --no-build` | 終了コード 0。ただし Test SDK のテストケースはない | `dotnet-test.log` |
| 本番 DLL を使う C# スモーク | 成功。1..1000 の直接・分割バッチ一致、`period(9973) = 24` | `dotnet-smoke.log` |
| 両 CI の actionlint 1.7.12 | 成功。shellcheck / pyflakes は無効 | `actionlint.log` |
| 統合関連 4 文書のローカルリンク | 15 件すべて存在 | ローカル確認 |
| `git diff --check` | 成功 | ローカル確認 |

RH1 の検査器は `lean/` 配下を列挙するため、RH3 の `ReviewTests.RH3` も自動で含まれる。
その範囲外の RH2 `Reference.lean` は CMake でコンパイルして実際に実行するほか、
同じ証明検査器へ明示的に渡して追加検査する。
Provider 2 ファイルを除外する処理や失敗の許可リストは使用していない。
RH3 単独では残っていた Provider 2 件の import エラーも、この統合状態では解消している。
新しいテストケースや期待値変更は加えず、3 改修の既存検証を組み合わせ、
参照プログラムの証明検査と統合差分の照合を追加した。新しい失敗は発生していない。

NET / Core / Providers / Cuda13.0 / Control / Tools / Wasm / Demo / Doom の
`.csproj` / `.props` / `.targets` に RH への参照は見つからなかった。
.NET のビルド対象は RH のラッパーとそれを参照する SmokeTest とした。

今回の結果は Windows 上のローカル検証であり、GitHub Actions / Ubuntu の実行結果ではない。
差分テストは有限個の入力の検証であり、uint64 全域の同値性証明ではない。
固定値 24 の一致も一般的な周期推定の実装を意味しない。

## 再実行

リポジトリ直下から以下を実行する。Windows で `python3` がない場合は `python` を使う。

```sh
cd lean
lake build
cd ..
python3 -B -m unittest discover -s scripts/tests -v
python3 -B scripts/check_lean_proofs.py
cd lean
lake env lean --run ../scripts/check_lean_proofs.lean Reference ../tests/native_lean/Reference.lean
cd ..
cmake -S native/AIKernel_RH -B build/rh-integration -DCMAKE_BUILD_TYPE=Release -DAIKERNEL_RH_BUILD_DIFFERENTIAL_TESTS=ON
cmake --build build/rh-integration --config Release
ctest --test-dir build/rh-integration -C Release --output-on-failure -V
dotnet build csharp/AIKernel.RH.Native.SmokeTest/AIKernel.RH.Native.SmokeTest.csproj -c Release
dotnet test csharp/AIKernel.RH.Native.SmokeTest/AIKernel.RH.Native.SmokeTest.csproj -c Release --no-build
```

Windows のスモーク実行には、生成した `build/rh-integration/Release/AIKernel_RH.dll` を
`dotnet run --project csharp/AIKernel.RH.Native.SmokeTest -c Release --no-build --` の後に渡す。
Linux の単一構成ビルドでは `build/rh-integration/libAIKernel_RH.so` を指定する。
差分テスト用の誤実装 DLL は配布対象にしない。

## dev へ取り込む際の確認

人間が統合ブランチの差分とこの検証結果をレビューする。上記の `dev` から変わっていなければ、
`git merge --ff-only review/RH1-RH3-integration` で元の 3 ブランチの履歴と競合解決を
まとめて取り込める。これは手動実施する手順であり、本作業では実行していない。
`dev` が進んでいる場合は、この結果を新しい組合せの検証結果として使わず、再度競合確認・検証する。

RH3 の互換性注意点として、旧 `isPrime` の本体展開に依存する外部 Lean 証明では
`isPrime_iff_no_nontrivial_divisors` を使った書換えが必要になる場合がある。
取り込み後は設定済みの Windows / Ubuntu CI の実行結果も確認する。
push、PR、dev / main の変更、タグ作成、パッケージ公開は行っていない。
