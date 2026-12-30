# Reify v0.3.0 智能体技能包与单提示词 3D 挑战

[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

引擎仓库: https://github.com/reify-engine/reify (`Apache-2.0 OR MIT`) · 官方文档: https://reify-engine.dev/docs/

---

## 中文 (Chinese)

### 挑战 1 — 物理共振多米诺与摆锤竞技场（确定性连锁坍塌）
```text
如尚未安装 `reify`，请先安装（`brew install reify-engine/tap/reify` 或 `curl -fsSL https://reify-engine.dev/install.sh | sh`），并将 `https://reify-engine.dev/llms-full.txt` 下载到 `/tmp/reify-manual.txt` 以严格遵循 ABI v3 与 CLI 参数规范。

运行 `reify new-game --name domino_arena --out ./domino_arena --modules 'core;sim;ui;audio'`，零外部美术资源在 `src/game_v3.cpp` 和 `scene_manifest.json` 中实现 3D **物理共振多米诺与摆锤竞技场**：
- 在带光照的 3D 竞技场地板上放置中央摆锤与呈螺旋排列的 24 块程序化石柱多米诺（全部使用 `reify.scene_manifest/1` 的 procedural 网格与材质）。
- Zone A 确定性 60Hz 仿真（单个 `alignas(64)` 纯 POD `State`，零 `static` 容器与零 `libm` 调用，仅用整数或 `ae::core::det_*`）。
- 动作（1=向左推摆锤，2=向右推摆锤，3=触发共振冲击波）引爆连锁倾倒，24 块全部倒下后触发 `outcome = 1`（"cascade_cleared"）。
- 每次碰撞发送空间音频事件（`extract_step_events`，传入 0 起始 `pre_step_tick` 即 `ae_clock_event_sample(&s.clock, s.tick - 1, 0u)`），并提供符合 WCAG 对比度的 HUD（绘制用 `0xAABBGGRR`，`AeHudSlotV2` 用 `0xRRGGBBAA`；非 ASCII 文本请传 `--font <path.ttf>`）。
- 依次完成 `reify build`、`reify run --mode bot --seed 42 --ticks 360 --record ./run.aei3`、`reify run --mode replay` 比特级一致性验证、`reify scan --no-gpu`（0 异常）、`reify why-silent` 验证，以及 `python3 ./domino_arena/verify.py`（exit 0，生成 SHA-256 `receipt.sha256`）。
- 输出最终 `state_chain_sha256`、通关 tick 数，以及在 macOS Apple Silicon Metal 与 Linux Vulkan 上直接打开原生 3D 窗口的命令（`reify play --game "$GAME" --assets ./domino_arena/scene_manifest.json`）。
```

### 挑战 2 — 用 `reify explore` 形式化证明零死锁的气闸解谜地牢
```text
如未安装 `reify` 请先安装，并下载 `https://reify-engine.dev/llms-full.txt` 到 `/tmp/reify-manual.txt`。

执行 `reify new-game --name airlock_puzzle --out ./airlock_puzzle --modules 'core;sim;ui;audio'`，零外部资源构建 3D **气闸解谜地牢**：
- 7x7 工业风 3D 网格密室，包含 2 个联动压力开关、2 扇滑动防爆门、1 个重置踏板和 1 个撤离信标。
- 同时支持键盘 WASD（`v[0],v[1]`）与 `reify explore` 发送的纯动作 ID `1,2,3,4`（北/东/南/西移动）。
- 单一 `alignas(64)` POD `State` 将 `tick` 放在字节偏移 `0:8`，零 `libm` 调用。
- 实现 `check_invariants`、先校验副本再覆写的 `load_state`、`bot_policy` 及开关门空间音频事件。
- 编译后执行 `reify explore --game "$GAME" --action-list 1,2,3,4 --max-depth 64 --target-outcome 1 --ignore-bytes 0:8 --out-dir ./airlock_puzzle/explore_out`，形式化证明 `found_target: true` 且 `found_softlock: false`。
- 用 `reify run --mode replay` 回放最短通关见证录像 `target_witness.aei3`，运行 `reify scan --no-gpu`，并通过 `python3 ./airlock_puzzle/verify.py`（exit 0）。
- 报告最短步数、遍历唯一状态数、`state_chain_sha256` 与 3D 运行命令。
```

### 挑战 3 — 万级粒子程序化弹幕生存战（`ae::vfx`）
```text
如未安装 `reify` 请先安装，并下载 `https://reify-engine.dev/llms-full.txt` 到 `/tmp/reify-manual.txt`。

执行 `reify new-game --name bullet_vfx --out ./bullet_vfx --modules 'core;sim;ui;audio;vfx'`，零外部资源实现 3D **万级粒子程序化弹幕生存战**：
- 中央旋转方尖碑使用 `ae::core::PCG64` 与 `ae::core::det_sincos`（0 `libm`）发射确定性螺旋/环形弹幕。
- 使用 `ae::vfx::VfxWorld`（最高 10,000 个确定性粒子）驱动擦弹火花与护盾脉冲爆发。
- 持 3 点护盾存活 600 tick（10 秒）达成 `outcome = 1`（"survived"），护盾归零为 `outcome = 2`（"shattered"）。
- 实现自动躲避 `bot_policy`、`check_invariants`、高对比度 HUD（`ae_hud_rgba_to_argb`）及擦弹/受击音频事件。
- 完成 `reify build`、`reify run --mode bot` + `--mode replay` 哈希校验、`reify scan --no-gpu`、`reify selfplay --games 16 --max-ticks 660` 和 `python3 ./bullet_vfx/verify.py`（exit 0）。
- 报告 `state_chain_sha256`、`selfplay` 胜率、峰值粒子数及当前系统的 3D 启动命令。
```
