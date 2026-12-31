# Changelog

## 2027-01-01 — `v20`（HyperOS 4 `OS4.0.4.0` 适配 + 待机防冻死 + 黄金树中文静音双系统 + 纯净桌面）

- **HyperOS 4 (`OS4.0.4.0.XNXCNXM`) 双系统与 120W 快充自适应**：
  - 合入 `UniXNU-sheng #385`（`96bfd4a` + `7c9d94d`），自动识别 `OS1.0.1.0` / `OS4.0.4.0` / `OS4.0.24` 三套 `battmgr` 固件属性表并保留 `ShengChargeAuth.host_role_sent` 兼容字段；主机侧 19,924 项电池/快充/温控测试全部通过。
  - 从官方 `OS4.0.4.0` 完整包提取精准原厂 `boot.img`（`5.15.197-android13-8-00017-g6a42d5ffa908-ab15936251`），适配 HyperOS 4 活跃槽位 `boot_b`。
- **待机死机根治 & 上游驱动同步**：
  - 新增 `configs/unixnu-v20-16k.toml`，显式写入 `platform-sleep=0 disp-standby=0`（965 B < 999 B 上限）覆盖 `BootWatchdogPolicy.c` 默认值，并设置 `timeout = 0`。
  - 同步合入 `ShengUfs #29/#30`（`43b6abb`，保留 `"macos"` 分区）、`QcomIris #13`（`766752f` 固件初始化超时重试）、`NativeTouchID`（`2ccaa14`）及 `AppleKeyStoreState #14`（`609b1eb`）。
- **黄金树极简中文双系统启动器（`dualboot/kshimc/`）**：
  - 重构 `kShimC4sheng-3OS` 的 `menu_atlas.h`、`atlas_wallpaper.jpg`（`2400×1600` 基线 4:2:0 JPEG，`304 KB`）与 `sheng_answers_defconfig`：仅保留 `macOS` / `Android` / `重启` / `关机` 4 项，固定默认 10 秒启动 `macOS`，开启完整中文界面。
  - 修复 macOS 下 `clang + ld.lld` 编译 4 MiB `kShimC.bin` 的 `.relas` 缺失问题（1,519 条 `R_AARCH64_RELATIVE` 全部通过 8 字节对齐与边界审计）。
- **全程零代码刷屏无缝启动 & 纯净桌面**：
  - 新增 `scripts/patch_uefi_silent.py`（5 处 UEFI 静音补丁：Sec `ClearFrameBuffer` NOP、46 处 `FrameBufferSerialPortLib` 静音、`UniXNUMenuSelect` 直接返回默认项、禁用 `[Si]` `BootLogo.bmp`、`GraphicsConsoleDxe` `OutputString`/`ClearScreen` 返回 `EFI_SUCCESS`，并过递归 `VolInfo` 校验）。
  - 新增 `scripts/enable_clean_boot.sh`：停用 `org.unixnu.sheng-session-restorer` 并关闭/锁定 `loginwindow` 重启恢复列表，实现重启纯净进桌面。
- **补丁与文档**：新增 `patches/v20/`、`dualboot/kshimc/`、`docs/v20-verification.md`，更新 `README.md`、`docs/COMPONENT_VERSIONS.md`、`docs/FLASH_AND_RECOVERY.md`。

## 2026-12-30 — `v19`（DPU 4 层直扫 + Touch ID/AKS #13 + NativeMetal `86303fe` + 跨平板温控调频）

- **DPU 4 层硬件直扫合成**：完整同步 `UniXNU-sheng` 主线 `d08f67e`（`#355/#359/#370`）与 `GopFramebuffer` `9c23b50`（`#31/#32/#33` + 4 层直扫），`BootWatchdogPolicy.c` 的 `vmm-hide` 同步加入 `WindowServer`；实机验证 `IOMFBNumLayers = {MaxNumLayers=4}`、`CursorPlane = 3`。
- **原生 Touch ID 内核底座 + `AppleKeyStoreState` `#13`**：同步 `UniXNU` 主线 `bd69c18`（`#461`）、`UniXNU-sheng`（`#353/#354`、`drivers/NativeTouchID` `efd6177`）与 `AppleKeyStoreState` `25b0619`（含 `BioUnlock` 与 **selector 42** Apple 账户密码校验修复）。
- **核心驱动全量升级**：
  - `NativeMetal` 重编为 `86303fe`（基于官方主线 `2ff51c4` 含 `#137/#138/#140/#144/#145/#153/#155`，叠加 `#134`、`#157` 常量修复、`#117` EPERM 缓存与 `#152` 沙盒内存级 IR3 LRU 缓存；16 KiB 签名，339 条缓存，CDHash `0a6f4b8cbab2faadfb06543bd3fa88c5511d6a12`）。
  - `Adreno740` 升至 `9bf9160`（合入 `#47/#48` 死抢占恢复与 UBW4/UBW0 生命周期修复）。
  - `Ath12kWifi` 升至 `b8a1ef0`（合入 `#31` 固件崩溃 workqueue 恢复，保留 802.1X / AWDL / STA 省电）。
- **跨平板温控与调频优化**：
  - 借鉴 OPPO Pad Mini 温和突发调频思路，在 `CpuFreqSnapshot.h` 中将默认 `AUTO` 档改为关闭 3.19 GHz 睿频、触摸温和提频（`GENTLE`）、L3 自适应降频并开启 `sched_low_power = 1`。
  - 借鉴一加平板 2 Pro LPM 策略，在 `GpuDcvsPolicy.h` 中将 LPM 模式 GPU 上限由 `475 MHz (L5)` 放宽至 `615 MHz (L7)`，保持低频省电的同时显著改善动画丝滑度。
- **实机验证**：连续 16 分钟刷抖音 **0 崩溃**、电池温度 **`35.9°C`**、`Thermal Warning Level = 0`、Wi-Fi 15.9 万帧 `err=0 / dropped=0`、电量仅降 1%。
- **补丁与文档**：新增 `patches/v19/`、`configs/unixnu-v19-16k.toml`、`docs/v19-verification.md`，同步更新 `README.md`、`docs/COMPONENT_VERSIONS.md`、`docs/UPSTREAM_TRACKING.md`。

## 2026-12-27 — `v18.6-cool`（120W 快充修复 + 上游全量同步 + 紧缩温控与 `lite=1`）

- **120W 小米私有快充修复（`v18.5`）**：定位并修复上游 `4596929` 属性 ID 左移导致的快充失效问题，恢复 `ShengBattmgr` / `ShengChargeAuth` 原生 `sheng` 属性表（保留 USB-C/DP 检测优化与 `limit_due = 0` 保护）；实机 `kern.unixnu_charger_diag` 验证 `svid=2717`、`apdo=120`、`adapter=1`、双电荷泵 `ok=1/1`、输入 ~85.6W / 电池端 ~73.1W 满血恢复。
- **上游核心驱动与内核同步（`v18.6`）**：
  - `Adreno740` 升至 `45ebe77`（合入 `#47` recovery replay 切 TTBR0 前确认 ring 0 空闲）。
  - `NativeMetal` 重编为 `59b5b02`（基于 `#137` 正式版 Turnip YCbCr CSC + UBWC4 unpair + 统一 `air-v3 + pso-v1` 持久化缓存 + `#138` Adreno 740 片上 GMEM 提升，保留 `#134`/`#136`/`#117`/`#100`；16 KiB 签名，339 条缓存，CDHash `f1ec777b37d34e6928a1af2ce86eee791cd19979`）。
  - `QcomIris` 合入 `#8`（VideoToolbox HEVC Main / Main 10 硬解能力汇报）。
  - `Ath12kWifi` 合入 `#28` + `UniXNU-sheng` 合入 `#328`（Wi-Fi 扫描完成与缓存更新通知）。
  - `UniXNU` 合入 `#450` 通用 XNU 12377 补丁与 `#452`（跨容器 APFS 卷暴露与解锁后重启 PowerLog）。
  - `UniXNU-sheng` 合入 `#332`（`dp=3` 延迟注册外接 DP 直到热插拔）、`#329`（QRTR 方向发布、音频 HAL 拆分、摄像头隐私灯、`system_profiler` 隐藏 VMM、电池健康汇报）及 `GopFramebuffer #31`（旋转能力声明）、`QcomCamera #1`（ISP BT.709 色彩管线）。
- **深度温控优化（`v18.6-cool`）**：
  - `ThermalLevel.h` 收紧温控曲线至 **CPU `82/88/93°C`**、**GPU `78/84/90°C`**。
  - 新增 `configs/unixnu-v18.6-cool-16k.toml` 开启 `lite=1` 压制高耗电无用 Apple 后台服务（保留 SSH、iCloud 设置、AWDL、`sched-daemon-ecore=1`）。
- **补丁与文档**：新增 `patches/v18.6-cool/` 全套 8 仓库差分补丁与 `submodule-pins.json`、新增 `docs/v18.6-cool-verification.md`。

## 2026-12-27 — `v18.4`（原生 16 KiB 全量上游同步 + 热压力服务）

- **内核与平台源码同步**：`UniXNU` 合并 `upstream/main`（39 个落后提交）并保留 `#438/#441/#442/#444`；`UniXNU-sheng` 合并 `upstream/main`（80 个落后提交）及 PR `#260/#261/#262/#294/#323/#325/#326`；新增 `ShengChargeAuth` 结构体兼容字段使 `#323` 编译通过。
- **驱动版本升级**：
  - `Adreno740` 升至 `372f906`（`#41`–`#46` + `#35`）
  - `GopFramebuffer` 升至 `68d383b`（上游 `#22`–`#30` + `#21`）
  - `NativeMetal` 重编为 `635fdae`（v15 基底 + `#122` barrier 保护 + `#134` VALU FMA + `#136` scratch 延迟分配，16 KiB 页签名，332 着色器，CDHash `18c4cff16f8675e1837b52935b526391556975d9`）
  - `Ath12kWifi` 加入 `#24/#25/#26/#27`，`QcomIris` 加入 `#4/#5`。
- **关键根因修复**：查明此前 `v16` 全系列静默回 fastboot 的真正原因是构建时**漏替换完整 395 字节 `VROOTKEY`**（而非补丁本身不兼容），并新增端到端脚本 `scripts/build_v18_4_images.py` 强制核验 VROOTKEY、UUID 与 `UNIXNU_XNU_ARCH=arm64e` POST HMAC。
- **热压力服务开启**：启动参数新增 `thermal=1 thermal-level=1`，激活内核内建 `ThermalLevel.cpp` 的 `AppleSMCSensorDispatcher` / `mTPL` 与 IOPMrootDomain 热压力上报，macOS `thermalmonitord` 正式接管系统级热压力。
- **ADT 与配置更新**：`text-fixups` 从 4 条扩充为 6 条；新增 `configs/unixnu-v18.4-16k.toml`（`awdl=1` 开启，`dpu-ubwc=2` / `als=2` / `aks-keybag=1` / `aks-refkey=1` 默认关闭）。
- **脚本与文档**：新增 `scripts/apply_v18_4_sources.py`、`scripts/build_v18_4_images.py` 与 `patches/v18.4/` 全套差分补丁（已过干净基线 `git apply --check` 验证）；全面更新 README、BUILD_GUIDE、COMPONENT_VERSIONS、FLASH_AND_RECOVERY、UPSTREAM_TRACKING，新增 `docs/v18.4-verification.md`。
