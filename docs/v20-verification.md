# `v20` 实机验证与适配记录（2026-12-31 ~ 2027-01-01）

## 1. 核心目标与达成情况

| 项目 | 验证结果 |
| :--- | :--- |
| **HyperOS 4 (`OS4.0.4.0.XNXCNXM`) 双系统兼容** | 活跃槽位切换至 `_b`，从官方完整包提取精准 `OS4.0.4.0` 原厂 `boot.img`（内核 `5.15.197-android13-8-00017-g6a42d5ffa908-ab15936251`），双系统正常互切 |
| **HyperOS 4 120W 快充自适应** | 合入 `UniXNU-sheng` `#385`（`96bfd4a` + `7c9d94d`），自动识别 `OS1.0.1.0` / `OS4.0.4.0` / `OS4.0.24` 三套 `battmgr` 固件属性表，主机侧 19,924 项电池/快充/温控测试全部 PASS |
| **待机死机根治** | 查明 `v19` 待机卡死根因：`BootWatchdogPolicy.c` 内建 `PE_builtin_boot_args` 默认开启 `platform-sleep=1`；`configs/unixnu-v20-16k.toml` 显式写入 `platform-sleep=0 disp-standby=0`（总长 965 B < 999 B 上限）覆盖生效 |
| **上游稳定性补丁** | 合入 `ShengUfs #29/#30`（`43b6abb`，保留 `"macos"` 分区）、`QcomIris #13`（`766752f` 固件初始化超时重试）、`NativeTouchID`（`2ccaa14`）、`AppleKeyStoreState #14`（`609b1eb`） |
| **黄金树极简中文双系统界面** | 基于 `kShimC4sheng-3OS` 重构 `menu_atlas.h` + `atlas_wallpaper.jpg`（`2400×1600`，`304 KB`）+ `sheng_answers_defconfig`：仅保留 `macOS` / `Android` / `重启` / `关机` 4 项，固定默认启动 `macOS`（10 秒），完整中文界面 |
| **全程零代码刷屏无缝启动** | 通过 `scripts/patch_uefi_silent.py` 完成 5 项 UEFI 二进制静音补丁（Sec 清屏 NOP + 46 处 `FrameBufferSerialPortLib` 静音 + `UniXNUMenuSelect` 直接返回默认项 + 禁用 `[Si]` Logo + `GraphicsConsoleDxe` `OutputString`/`ClearScreen` 静音），实现黄金树界面直接衔接苹果读条 |
| **macOS 纯净桌面启动** | 通过 `scripts/enable_clean_boot.sh` 停用 `org.unixnu.sheng-session-restorer` 并关闭/锁定 `loginwindow` 会话恢复，重启后不再自动弹出旧软件 |
| **macOS 重启回 Fastboot 根治** | 查明 `fastboot set_active b` 会把 `slot-successful:b` 重置为 `no` 且 macOS 不调用 Android `bootctrl`；刷机后不再重复执行 `set_active b`，进一次澎湃 OS 4 桌面即可永久将 `slot-successful:b` 写回 `yes` |

## 2. 实机验证产出镜像哈希（本地自打包复核）

| 分区目标 | 文件名 | 大小 | SHA-256 |
| :--- | :--- | :--- | :--- |
| **`boot_b`（主槽，中文黄金树双系统 + 静音无缝启动）** | `boot_b-dualboot-OS4.0.4.0-v20.img` | `131,784,704` B | `160c90eae5f3abbd0ab2f5b48fcc603aa478885c0d2cf7aa8795d08b18761579` |
| **`boot_a`（备槽，静音直进 macOS v20 兜底）** | `sheng-huanmeng-16g-455g-v20.img` | `78,561,280` B | `2a6589f224310cce5cc28eb27d60e0ac194ca4e4571c248fc14701b06a939ba5` |
| **4 MiB 自定义 `kShimC4` 运行时** | `kShimC.bin`（1,519 条 `R_AARCH64_RELATIVE`） | `4,194,304` B | `702300f3fa742cca4284eece51089850ae4c47715e41bb4df08bc96b4ea970bf` |
