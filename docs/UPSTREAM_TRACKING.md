# 上游跟进与 Issue / PR 跟踪

本文件记录 `v14` 基线对应的上游仓库状态、已合入项、主动跳过项，以及向 UniXNU / 幻梦仓库提交的反馈。

## 1. 上游仓库基线（`v14`）

| 仓库 | `v14` 基线提交 | 说明 |
| :--- | :--- | :--- |
| `UniXNU/UniXNU` | `f6d2ecbb` | 加 `-fmacro-prefix-map` (`patches/v14/` / `patches/UniXNU/0002-xnu-fmacro-prefix-map.patch`) |
| `UniXNU/UniXNU-sheng` | `ec3a65f` + `#247` + `#200` + `ShengUfs` `macos` 分区 + Data UUID | 包含 `#250` GPU DCVS、`#251`–`#253` 官方 C++23 & `__PRELINK_TEXT` 修复；完整 diff 见 `patches/v14/UniXNU-sheng-v14-16k.patch` |
| `UniXNU/NativeMetal` | `cb6ca42` + PR `#86` + PR `#83` (`9a951be3`) | 跳过 `#87`/`#88`；完整 diff 见 `patches/v14/NativeMetal-v14-pr83-pr86-on-cb6ca42.patch` |
| `UniXNU/GopFramebuffer` | `cbc3217` (PR `#20`) | `bool sheng_display_standby_wait_awake()`；diff 见 `patches/v14/GopFramebuffer-pr20-wait-awake-bool.patch` |
| `zus12873/unixnu-huanmeng` | `7aedfbe` | 文档与打包参考 |
| `KuriyamaMirai08/kShimC4sheng-3OS` | 本地双系统镜像 | 保留 `kShimC4` 与 392 字节 `KPMF` 双系统表 |

## 2. 本仓库向 16K 底座合入的上游更新

- **`UniXNU-sheng#250` (`82c7918`)**: GPU DCVS 恢复主线 `simple_ondemand` 阈值（85% 顶频、80ms 降频、1.1x 平滑爬升），保留 `display_wake` 与温控滞回。
- **`UniXNU-sheng#251`–`#253`**: 官方修复 `ShengFastRpc.cpp` C++23 `-Werror` 编译问题，并把 107 KiB 传感器注册表和 VFS/监听器字符串移出 `__PRELINK_TEXT`。
- **`NativeMetal#83` + `#86`**: Tier-2 bindless 防护、`load_global` 推测提升防护、sub-16x16 LRZ、原子读写一致性、commit-time argbuf CPU 同步，以及函数克隆 `_uboSpec*` / `_binningVariant*` 拷贝修复。
- **`E-090aa71`（`AppPredictionClient`）**: 通过 ADT `/chosen/text-fixups` 生效，已在本机 16K 实机验证 4/4 `applied`，`Apps.app` 列表完整恢复。

## 3. 主动跳过项（请勿盲目合入）

- **摄像头栈 `UniXNU-sheng#255/#258` + `UniXNU#406-#408`**: `v14` 未合入，且配套 `UniXNU#409`（`arm_vm_init` 映射 `__NATIVE_RODATA`）仍未合入；后续单独开分支验证。
- **`NativeMetal#87/#88`**: `#88` 仅解决 `#87` 的 `@try/@finally` 在 `-fno-objc-exceptions` 下编译失败问题；`#87` 在实机上曾导致 `WindowServer` 126% CPU 卡死，继续跳过。
- **`als=2` (`#249`)**: 共享 Apps SMMU 重编程与 `Ath12kWifi` 启动冲突，保持关闭。
- **`dpu-ubwc=2`**: 实机 120Hz `fence_waits` 从 0.1% 飙升至 88.3%，`waits>=8ms` 58.4%，保持关闭。
- **`platform-sleep=1` / `disp-standby=3` / `awdl=1`**: 实机隔离确认会引发间歇冻死（`ping` 仍通但桌面/SSH 卡死），`r6`/`v14` 保持关闭。
- **`aks-data-identity=2`**: 生成新 AKS 身份导致现有 iCloud / 蓝牙 LTK 失效，保持关闭。

## 4. 我们提交的上游跟踪项

- `UniXNU/UniXNU-sheng#254` (PR): `ShengFastRpc` C++23 & sensor blob `__DATA_CONST` 修复（与上游 `#251/#252` 同类，待维护者决定是否关闭）。
- `UniXNU/UniXNU-sheng#256` (Issue): 16K 16GB 实机反馈（`als=2` Wi-Fi 冲突、`dpu-ubwc=2` fence_waits、`wifi_aspm+awdl` 断流、`ping` 活着但画面/SSH 冻死）。
- `UniXNU/NativeMetal#89` (PR): `NMV2ParallelRenderCommandEncoder` `@try/@finally` 清理（与 `#88` 同源）。
- `UniXNU/NativeMetal#90` (Issue): `cb6ca42` 上 Electron/Chromium 抖音视频花屏、B 站 `Helper (GPU)` 内核 `U` 态死锁。
- `UniXNU/UniXNU#405` (PR): `-fmacro-prefix-map` 防止 `__PRELINK_TEXT` 溢出。
- `zus12873/unixnu-huanmeng#2` (Issue): 16GB 原生 16K 实机验证（含 `Apps.app` PASS）与全部坑点汇总。
- `zus12873/unixnu-huanmeng#1` (PR): 16GB 档位实机交接记录更新。
