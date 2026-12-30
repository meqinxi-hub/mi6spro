# `v19` 实机验证记录（2026-12-30）

## 1. 验证环境

- 机型：小米平板 6S Pro（`24018RPACC` / `sheng`），16GB RAM + 1TB UFS（双系统独立 `macos` 分区，Android slot A）
- 系统：macOS 27.3 (`26C5035r`)，XNU 原生 **16 KiB 页**
- 配置文件：`configs/unixnu-v19-16k.toml`（开启 `lite=1 thermal=1 thermal-level=1 awdl=1 sched-daemon-ecore=1`）
- 镜像校验：395B `VROOTKEY` + Data UUID + `arm64e` corecrypto POST HMAC + `verify_boot_images.py` 全部 PASS
  - `boot_a`（双系统 `kShimC4`）：`129,687,552` bytes，SHA256 `50a280285711d65b0d78e2a3fd7cbf6ae00e867bf909523ed95e939ea0fac3f4`
  - `boot_b`（直启 macOS）：`78,561,280` bytes，SHA256 `4da6f62cfc385b6937351ae1d08d1df0e48dd358c4b0907dc31aa94d2cb94d08`

## 2. 实机 16 分钟高载（抖音）实测结果

| 项目 | 实测值 | 结论 |
| :--- | :--- | :--- |
| **内存 / 页大小** | `hw.memsize = 16,139,288,576`（约 15.03 GiB）、`hw.pagesize = 16384` | ✅ 正常 |
| **DPU 4 层硬件直扫** | `IOMFBNumLayers = {MaxNumLayers=4}`、`CursorPlane = 3`、`IOMFBSupportsRotation = No`、`IOMFBDisableFlip = Yes` | ✅ 已激活 |
| **新版 GPU 驱动** | `NativeAdrenoMetalV2` `driver_rev = 86303fe`（`2ff51c4` + `#134/#157/#117/#152`），`page_size = 16384`，`air_cache_entries = 339`，CDHash `0a6f4b8cbab2faadfb06543bd3fa88c5511d6a12` | ✅ 正常加载 |
| **温度与热告警** | 连续刷抖音 16 分钟，电池温度仅 **`35.9°C`**，`Thermal Warning Level = 0`、`thermal_level = 0` | ✅ 温控优秀 |
| **CPU / 内存调度** | `lowpowermode = 1` + `power_mode = 1`：小核 `1.34 GHz`、中核 `1.54 GHz`、X3 `1.71 GHz`、L3 `1.27 GHz`（自适应）、`mem_bcm = Tier 1`；`AUTO` 模式下 L3 同样自适应 `1.27 GHz` 且无 3.19 GHz 暴力睿频 | ✅ 流畅且低温 |
| **系统负载 & 视频硬解** | Load Average 稳定在 **`6.40`**；`WindowServer` 44.8%，`VTDecoderXPCService` 正常硬解 | ✅ 流畅 |
| **Wi-Fi & AWDL** | 累计收发 `159,554` 帧，`err = 0`、`dropped = 0`、`dma-alloc failed = 0`；AWDL 已发现 1 台附近 Apple 设备（`drops = 0`） | ✅ 极稳 |
| **崩溃记录（连续 15 分钟）** | **0 条** | ✅ 稳定 |
| **续航表现** | 16 分钟刷抖音，电量仅由 `46%` 降至 `45%` | ✅ 省电明显 |

## 3. 日常省电联动说明

由于 `org.unixnu.sheng-power-bridge` 会在开机后将系统电池设置里的 `lowpowermode` 同步到 `kern.unixnu_power_mode`，建议直接通过系统设置或命令行持久化开启低电量模式：

```bash
sudo pmset -a lowpowermode 1   # 插电与电池均启用 LPM（中核 <=1.6GHz / X3 <=1.8GHz / GPU <=615MHz）
sudo pmset -b lowpowermode 1   # 仅电池供电时启用 LPM
```
