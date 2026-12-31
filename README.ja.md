# Reify v0.3.2 エージェントスキル & ワンプロンプト 3D チャレンジ

[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

エンジン本体: https://github.com/reify-engine/reify (`Apache-2.0 OR MIT`) · 公式ドキュメント: https://reify-engine.dev/docs/

---

## 日本語 (Japanese)

### チャレンジ 1 — 物理共振ドミノ＆振り子アリーナ（決定論的連鎖崩壊）
```text
`reify` が未導入ならインストールし（`brew install reify-engine/tap/reify` または `curl -fsSL https://reify-engine.dev/install.sh | sh`）、`https://reify-engine.dev/llms-full.txt` を `/tmp/reify-manual.txt` に保存して ABI v3 と CLI フラグを厳密に守ってください。

`reify new-game --name domino_arena --out ./domino_arena --modules 'core;sim;ui;audio'` を実行し、外部アセット 0 バイトの 3D **物理共振ドミノ＆振り子アリーナ** を `src/game_v3.cpp` と `scene_manifest.json` で実装してください：
- 照明付きアリーナ床の中央に振り子、周囲に螺旋配置された 24 本のプロシージャル石柱ドミノ（すべて `reify.scene_manifest/1` の procedural メッシュ・マテリアル）。
- Zone A 決定論 60Hz シミュレーション（単一 `alignas(64)` 純粋 POD `State`、`static` コンテナおよび `libm` 呼び出し 0 件、整数または `ae::core::det_*` のみ使用）。
- アクション（1=左スイング、2=右スイング、3=共振衝撃波）で連鎖倒壊を起こし、24 本すべて倒すと `outcome = 1`（"cascade_cleared"）。
- 衝突ごとの空間オーディオキュー（`extract_step_events`、0 始まり `pre_step_tick` で `ae_clock_event_sample(&s.clock, s.tick - 1, 0u)` を指定）と WCAG 準拠 HUD（描画 `0xAABBGGRR`、HUD スロット `0xRRGGBBAA`、非 ASCII 表示時は `--font <path.ttf>` を指定）。
- `reify build`、`reify run --mode bot --seed 42 --ticks 360 --record ./run.aei3`、`reify run --mode replay` のビット完全一致、`reify scan --no-gpu` 異常 0 件、`reify why-silent`、`python3 ./domino_arena/verify.py`（exit 0、SHA-256 `receipt.sha256` 発行）まで完了してください。
- 最終 `state_chain_sha256`、クリアティック数、macOS Apple Silicon Metal および Linux Vulkan 共通のネイティブ 3D 起動コマンド（`reify play --game "$GAME" --assets ./domino_arena/scene_manifest.json`）を報告してください。
```

### チャレンジ 2 — `reify explore` で詰みゼロを証明するエアロック・パズルダンジョン
```text
`reify` が未導入ならインストールし、`https://reify-engine.dev/llms-full.txt` を `/tmp/reify-manual.txt` に取得して ABI v3 仕様に従って実装してください。

`reify new-game --name airlock_puzzle --out ./airlock_puzzle --modules 'core;sim;ui;audio'` でプロジェクトを作成し、外部アセット 0 バイトの 3D **エアロック・パズルダンジョン** を構築してください：
- 7x7 グリッド空間に連動感圧スイッチ 2 個、開閉隔壁 2 枚、リセットパネル、脱出ビーコンを配置。
- WASD（`v[0],v[1]`）に加え、`reify explore` が送る bare action ID `1,2,3,4`（北・東・南・西移動）をそのまま解釈できるよう実装。
- 単一 `alignas(64)` POD `State` のオフセット `0:8` に `tick` を配置し、`libm` 呼び出し 0 件を維持。
- `check_invariants`、コピー検証付き `load_state`、`bot_policy`、ドア開閉オーディオキューを実装。
- `reify build` 後、`reify explore --game "$GAME" --action-list 1,2,3,4 --max-depth 64 --target-outcome 1 --ignore-bytes 0:8 --out-dir ./airlock_puzzle/explore_out` で `found_target: true` かつ `found_softlock: false` を形式証明してください。
- 最短証人テープ `target_witness.aei3` を `reify run --mode replay` で再生し、`reify scan --no-gpu` と `python3 ./airlock_puzzle/verify.py`（exit 0）を通過させてください。
- 最短手数、探索状態数、`state_chain_sha256`、3D 表示手順を報告してください。
```

### チャレンジ 3 — 10,000 パーティクル・プロシージャル弾幕サバイバル（`ae::vfx`）
```text
`reify` が未導入ならインストールし、`https://reify-engine.dev/llms-full.txt` を `/tmp/reify-manual.txt` に取得して ABI v3 仕様に従って実装してください。

`reify new-game --name bullet_vfx --out ./bullet_vfx --modules 'core;sim;ui;audio;vfx'` でプロジェクトを作成し、外部アセット 0 バイトの 3D **10,000 パーティクル弾幕サバイバル** を実装してください：
- 中央の回転オベリスクから `ae::core::PCG64` と `ae::core::det_sincos`（0 `libm`）で決定論的な螺旋・リング弾幕を生成。
- グレイズ火花とシールドパルスに最大 10,000 粒子の `ae::vfx::VfxWorld` を接続。
- シールド 3 枚で 600 ティック（10 秒）生存すると `outcome = 1`（"survived"）、0 枚で `outcome = 2`（"shattered"）。
- 回避 `bot_policy`、`check_invariants`、高コントラスト HUD（`ae_hud_rgba_to_argb`）、グレイズ・被弾オーディオキューを実装。
- `reify build`、`reify run --mode bot` と `--mode replay` のハッシュ一致、`reify scan --no-gpu`、`reify selfplay --games 16 --max-ticks 660`、`python3 ./bullet_vfx/verify.py`（exit 0）まで検証してください。
- `state_chain_sha256`、`selfplay` 勝率、最大パーティクル数、3D 起動コマンドを報告してください。
```
