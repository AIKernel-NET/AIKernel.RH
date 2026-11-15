# AIKernel.RH

Interface-Led Architecture for the Riemann Hypothesis — リーマン予想のためのインターフェース主導アーキテクチャ

AIKernel.RH is a research repository for Lean definitions and proofs, a native
C prime/phase API, C# interop samples, and ILA research documents. It does not
provide a proof of the Riemann Hypothesis. The current executable model counts
nontrivial divisors; the prime-wave and equidistribution models remain research
specifications.

現行コードは、非自明約数の個数を干渉エネルギーとして扱う有限的なモデルです。
論文の研究目標と、実装・検証済みの機能を以下で区別します。

## Current implementation / 現在の実装

| 領域 | 実装されている内容 | 参照先 |
|---|---|---|
| Lean | 位相、非自明約数の個数、局所場、素数・安定固定点の同値性、PG1224 の健全性・完全性 | [Lean README](lean/README.md) |
| Native C | エネルギー・素数判定、位相、検索、バッチ処理の共有ライブラリ | [C ABI](docs/ffi-prime-phase-generator.md) |
| C# | P/Invoke ラッパー、並列・分割バッチのサンプル、実 DLL を呼ぶコンソールスモークプログラム | [Native wrapper](csharp/AIKernel.RH.Native/PrimePhaseNative.cs)、[SmokeTest](csharp/AIKernel.RH.Native.SmokeTest/Program.cs) |
| Provider | 周波数と ℚ 上の線形独立性を要求する `UniformPhaseProvider` クラスの定義 | [Lean source](lean/ILA/Provider/Provider.lean) |
| Research | `IUniformPhaseProvider`、prime-wave、位相遷移、一様分布、相殺境界の仕様・論文 | [文書一覧](docs/README.md) |

トーラス軌道の可視化、位相遷移シミュレーター、C# の
`IUniformPhaseProvider` 実装・注入テストはまだありません。
Lean の `UniformPhaseProvider` クラスも、一様分布や相殺境界の証明を含みません。

## Primality and model boundaries / 素数判定とモデルの範囲

- 素数性の基準は Mathlib の `Nat.Prime` です。既存名
  `ILA.Primegenerator.isPrime` は、その互換用の定義として残しています。
  以前の「`n > 1` かつ非自明約数がない」という条件との同値性も証明しています。
- `interferenceEnergy` は非自明約数の個数です。`0` と `1` でも値は `0` なので、
  `isStableFixedPoint` は別途 `n > 1` を要求します。
- `interferenceEnergy_fast` は同じ値を `Finset` で表した実装です。
  この名前は計算量の改善を保証しません。
- `PG12` / `PG24` の剰余候補は `2` と `3` を含みません。
  `PG1224` は両者を明示的に含め、`Nat.Prime` による検証と組み合わせています。
- `generates g n` は `g` に依存しない仕様上の素数性契約です。
  `generatesImpl g n` は `g.generate n` を評価します。組み込みの `PG12` /
  `PG24` / `PG1224` は候補と `Nat.Prime` の論理積を使います。
- `Dynamic.lean` の `step` は、安定点を維持し、それ以外を `2` へ正規化するモデルです。
  時間発展する prime-wave シミュレーターの実装ではありません。

### Period API / 周期 API

`FFI.estimatePeriodU64`、C の `estimate_period`、C# の
`PrimePhaseNative.EstimatePeriod` は、**入力に関係なく常に `24` を返す仮実装**です。
これは剰余環の固定サイズを返しており、入力データから周期を推定する機能や、
素数波動の周期に関する証明を提供しません。既存の API 名と戻り値を維持しています。

## Build and check / ビルドと検証

Lean と Mathlib の版は `lean/lean-toolchain` と `lean/lake-manifest.json` で固定します。
elan を導入した環境で次を実行してください。

```sh
cd lean
lake build
lake exe primegenerator
```

`lake build` はコンソールプログラムと `ReviewTests` の回帰証明を検証します。
回帰証明には旧素数条件との同値性、`0` / `1` の除外、`2` / `3` の扱い、
周期 API の仮実装の契約を含めます。これは全ソースを一括で import する検査ではありません。

全 Lean ソースのビルドと未証明宣言の検査は [Lean の検証手順](lean/README.md) を参照してください。
本番 C API と独立した Lean 実行結果の比較、および意図的な誤実装の検出は
[C / Lean 差分テスト](tests/native_lean/README.md) で行います。
両検査のワークフローはリポジトリ直下の `.github/workflows/` にあります。

CMake 3.20 以上と C11 コンパイラーを使い、リポジトリ直下で C ライブラリをビルドします。

```sh
cmake -S native/AIKernel_RH -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native --config Release
```

Windows の Visual Studio 構成では、.NET 10 SDK で既存スモークプログラムを実行できます。

```sh
dotnet run --project csharp/AIKernel.RH.Native.SmokeTest -c Release -- build/native/Release/AIKernel_RH.dll
```

Linux の単一構成ビルドでは最後の引数を `build/native/libAIKernel_RH.so` に替えます。
スモークプログラムは呼出し結果を表示するサンプルで、テスト SDK の単体テストではありません。
本番 C ライブラリは独立した C 実装であり、Lean が生成したコードをリンクしていません。

## Repository structure / リポジトリ構成

```text
AIKernel.RH/
├── README.md
├── LICENSE
├── docs/                       # 論文・仕様・研究記録
│   ├── paper/
│   ├── research-notes/
│   └── diagrams/               # architecture.svg / phase-diagram.svg
├── lean/                       # Lean 定義・証明・ReviewTests
├── native/AIKernel_RH/          # C ABI と CMake
├── csharp/                     # Native ラッパーと SmokeTest
├── scripts/                    # Lean 全ソース検査と検査器の回帰テスト
└── tests/native_lean/           # 独立 Lean 参照と C API の差分テスト
```

## License / ライセンス

既存の区分は [LICENSE](LICENSE) を参照してください。
`lean/`、`csharp/`、`scripts/` は MIT、`docs/` は CC-BY-4.0 と記載されています。

## Contributions / コントリビューション

Lean の形式化、数値実験、可視化、文書改善、数学的解析への貢献を歓迎します。
研究上の仮定、証明済みの命題、実装の範囲を明示してください。

## Author / 著者

**Takuya Sogawa** — AIKernel.NET — ORCID: 0009-0009-7499-2595
