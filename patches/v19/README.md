# v19 16K 源码补丁说明

本目录内的 5 个 patch 文件与 `submodule-pins.json` 完整还原本仓库当前实机在跑的 **`v19`（原生 16 KiB，DPU 4 层硬件直扫 + 原生 Touch ID / AKS selector 42 + NativeMetal `86303fe` + 跨平板温控调频 + 120W 快充）** 内核与驱动源码。

## 1. 精确上游基线（2026-12-30）

| 仓库 | 上游基线 commit | 对应 patch |
| :--- | :--- | :--- |
| `UniXNU/UniXNU` | `bd69c18` | `UniXNU-upstream-to-v19.patch` |
| `UniXNU/UniXNU-sheng` | `d08f67e` | `UniXNU-sheng-upstream-to-v19.patch` |
| `UniXNU/NativeMetal` | `2ff51c4`（含 `#137/#138/#140/#144/#145/#153/#155`） | `NativeMetal-2ff51c4-to-v19.patch` |
| `UniXNU/Ath12kWifi` | `247804b`（含 `#28/#31`） | `Ath12kWifi-main-to-v19.patch` |
| `UniXNU/QcomIris` | `3944d59`（含 `#4`） | `QcomIris-main-to-v19.patch` |
| `UniXNU/Adreno740` | `9bf9160`（含 `#47/#48`） | 与上游完全一致，见 `submodule-pins.json` |
| `UniXNU/GopFramebuffer` | `9c23b50`（含 `#31/#32/#33` + 4 层 DPU） | 与上游完全一致，见 `submodule-pins.json` |
| `UniXNU/AppleKeyStoreState` | `25b0619`（含 `#13` BioUnlock + selector 42） | 与上游完全一致，见 `submodule-pins.json` |
| `UniXNU/QcomCamera` | `96de4b5`（含 `#1` BT.709） | 与上游一致，见 `submodule-pins.json` |
| `UniXNU/NativeTouchID` | `efd6177`（`#1`） | 与上游完全一致，见 `submodule-pins.json` |

## 2. 相对 `v18.6-cool` 的核心变更

1. **DPU 4 层硬件直扫合成（官方主线 `#355/#359/#370` + `GopFramebuffer 9c23b50`）**：
   - `IOMFBNumLayers = {MaxNumLayers=4}`、`CursorPlane = 3`，并在 `BootWatchdogPolicy.c` 的 `vmm-hide` 中加入 `WindowServer` 以激活 macOS GPLite 独立视频与光标平面，显著降低 WindowServer GPU 合成开销与发热。
2. **原生 Touch ID 内核底座 + `AppleKeyStoreState` `#13`（`25b0619`）**：
   - 同步 `UniXNU #461`、`UniXNU-sheng #353/#354`、`drivers/NativeTouchID`（`efd6177`）以及 `KeyStoreProbe.cpp` 的 `native_aks_caller_is_lastatus()`。
   - 同步 `AppleKeyStoreState` `#13` 的 `BioUnlock` 与 **selector 42**（与小米平板 8 Pro 同款 Apple 账户密码校验修复）。
3. **`NativeMetal` 升级至 `86303fe`（16 KiB 页签名，339 条缓存，CDHash `0a6f4b8cbab2faadfb06543bd3fa88c5511d6a12`）**：
   - 基于官方主线 `2ff51c4`（`#137/#138/#140/#144/#145/#153/#155`），叠加 `#134`（`ir3_nosalu`）、`#157`（`ir3_nosalu` 图形常量文件分区修复）、`#117`（macOS 沙盒 fsync EPERM 保留缓存）、`#152`（沙盒进程内存级 `NMV2AirMemCache` IR3 LRU 缓存，补齐 `#include <list>`）。
4. **跨平板温控与调频优化（借鉴 OPPO Pad Mini & 一加平板 2 Pro）**：
   - `package/CpuFreqSnapshot.h`：`AUTO` 默认档位关闭 X3 3.19 GHz 暴力睿频（`allow_turbo = 0`）、触摸提频改为温和模式（`SHENG_CPUFREQ_HID_GENTLE`）、L3 缓存改为自适应降频（`SHENG_CPUFREQ_L3_ADAPTIVE`）、开启 `sched_low_power = 1` 优先调度至 A710 减少盲目唤醒 X3。
   - `package/GpuDcvsPolicy.h`：LPM 模式下 GPU 上限由 `L5 (475 MHz)` 放宽至 `L7 (615 MHz)`，保持待机/视频低频 `220 MHz` 凉快的同时提升动画与界面流畅度。
5. **保留全部既有稳定与避坑项**：
   - 完整保留 `v18.5` 120W 小米私有快充表、`v18.6-cool` 紧缩温控曲线（CPU `82/88/93°C` / GPU `78/84/90°C`）、`lite=1` 启动参数、`ShengUfs` 双系统 `"macos"` 分区、395B `VROOTKEY` + Data UUID + `arm64e` POST HMAC。
