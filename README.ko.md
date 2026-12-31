# Reify v0.3.2 에이전트 스킬 & 원프롬프트 3D 챌린지

[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

엔진 본체: https://github.com/reify-engine/reify (`Apache-2.0 OR MIT`) · 공식 문서: https://reify-engine.dev/docs/

---

## 한국어 (Korean)

### 챌린지 1 — 물리 공진 도미노 & 진자 아레나 (결정론적 연쇄 반응)
```text
`reify`가 없으면 먼저 설치하고(`brew install reify-engine/tap/reify` 또는 `curl -fsSL https://reify-engine.dev/install.sh | sh`), `https://reify-engine.dev/llms-full.txt`를 `/tmp/reify-manual.txt`로 받아 ABI v3 규칙과 CLI 플래그를 정확히 지켜줘.

`reify new-game --name domino_arena --out ./domino_arena --modules 'core;sim;ui;audio'`로 프로젝트를 생성하고 외부 에셋 0바이트로 3D **물리 공진 도미노 & 진자 아레나**를 `src/game_v3.cpp`와 `scene_manifest.json`으로 구현해줘:
- 조명된 아레나 바닥 위 중앙 진자와 나선형으로 배치된 24개 절차적 석조 도미노(`reify.scene_manifest/1`의 procedural 메시/재질만 사용).
- Zone A 결정론 60Hz 시뮬레이션(단일 `alignas(64)` 순수 POD `State`, `static` 컨테이너·`libm` 호출 0건 — 정수 연산 또는 `ae::core::det_*`만 사용).
- 액션(1=진자 좌측 가속, 2=우측 가속, 3=공진 충격파)으로 연쇄 전도를 일으키고 24개가 모두 쓰러지면 `outcome = 1`("cascade_cleared") 달성.
- 충돌마다 공간 오디오 큐(`extract_step_events`, 0-기반 `pre_step_tick`으로 `ae_clock_event_sample(&s.clock, s.tick - 1, 0u)` 호출)와 WCAG 대비를 통과하는 HUD(`0xAABBGGRR` 드로우 vs `0xRRGGBBAA` `AeHudSlotV2`, 한글/UTF-8 사용 시 `--font <path.ttf>` 지정) 출력.
- `reify build` -> `reify run --mode bot --seed 42 --ticks 360 --record ./run.aei3` -> `reify run --mode replay` 비트 일치 확인 -> `reify scan --no-gpu` 이상 0건 -> `reify why-silent` 사운드 확인 -> `python3 ./domino_arena/verify.py` (exit 0, SHA-256 `receipt.sha256` 생성)까지 완주해줘.
- 마지막에 `state_chain_sha256`, 클리어 틱 수, macOS Apple Silicon Metal 및 Linux Vulkan에서 바로 3D 창을 여는 네이티브 명령(`reify play --game "$GAME" --assets ./domino_arena/scene_manifest.json`)을 알려줘.
```

### 챌린지 2 — `reify explore`로 소프트락 0을 수학적으로 증명하는 에어락 퍼즐 던전
```text
`reify`가 없으면 설치하고(`brew install reify-engine/tap/reify` 또는 `curl -fsSL https://reify-engine.dev/install.sh | sh`), `https://reify-engine.dev/llms-full.txt`를 `/tmp/reify-manual.txt`로 받아 규칙을 엄수해줘.

`reify new-game --name airlock_puzzle --out ./airlock_puzzle --modules 'core;sim;ui;audio'`로 프로젝트를 만들고 외부 에셋 0바이트 3D **에어락 퍼즐 던전**을 구현해줘:
- 7x7 3D 격자 구역에 연동 압력판 2개, 슬라이딩 격벽 2개, 리셋 타일, 탈출 비콘 배치.
- 키보드 WASD(`v[0],v[1]`)는 물론, `reify explore`가 `v[0]==0 && v[1]==0`으로 호출하는 단일 액션 ID `1,2,3,4`(북/동/남/서 이동)도 완벽히 동작하도록 구현.
- 단일 `alignas(64)` POD `State`의 바이트 오프셋 `0:8`에 `tick`을 두고, `libm` 호출 0건 유지.
- `check_invariants`(벽 관통 금지, 문/스위치 정합성, 단조 틱), 안전한 복사 검증 `load_state`, `bot_policy`, 문 개방 오디오 큐 구현.
- `reify build` 후 `reify explore --game "$GAME" --action-list 1,2,3,4 --max-depth 64 --target-outcome 1 --ignore-bytes 0:8 --out-dir ./airlock_puzzle/explore_out`를 실행해 `found_target: true`와 `found_softlock: false`를 증명해줘.
- 생성된 최단 증인 테이프 `target_witness.aei3`를 `reify run --mode replay`로 재생하고 `reify scan --no-gpu`와 `python3 ./airlock_puzzle/verify.py`(exit 0)까지 통과시켜줘.
- 최단 클리어 깊이, 탐색된 고유 상태 수, `state_chain_sha256`, 3D 실행 명령을 보고해줘.
```

### 챌린지 3 — 10,000 입자 · 절차적 조형 탄막 서바이벌 (`ae::vfx`)
```text
`reify`가 없으면 설치하고(`brew install reify-engine/tap/reify` 또는 `curl -fsSL https://reify-engine.dev/install.sh | sh`), `https://reify-engine.dev/llms-full.txt`를 `/tmp/reify-manual.txt`로 받아 규칙을 엄수해줘.

`reify new-game --name bullet_vfx --out ./bullet_vfx --modules 'core;sim;ui;audio;vfx'`로 프로젝트를 만들고 외부 에셋 0바이트 3D **10,000 입자 탄막 서바이벌**을 구현해줘:
- 중앙 회전 오벨리스크가 `ae::core::PCG64`와 `ae::core::det_sincos`(0 `libm`)로 결정론적 나선·링 탄막을 쏘는 3D 아레나.
- 스침(그레이즈) 스파크와 실드 펄스 폭발에 최대 10,000개 결정론 입자를 처리하는 `ae::vfx::VfxWorld`를 연동.
- 실드 3개를 지키며 600틱(10초) 생존하면 `outcome = 1`("survived"), 실드 0이면 `outcome = 2`("shattered").
- 자동 회피 `bot_policy`, `check_invariants`, 고대비 HUD(`ae_hud_rgba_to_argb`), 그레이즈/피격 오디오 큐 포함.
- `reify build`, `reify run --mode bot` + `--mode replay` 해시 일치, `reify scan --no-gpu`, `reify selfplay --games 16 --max-ticks 660`, `python3 ./bullet_vfx/verify.py`(exit 0)까지 전부 검증해줘.
- `state_chain_sha256`, `selfplay` 봇 승률, 최대 입자 수, 내 OS용 3D 실행 명령을 정리해줘.
```
