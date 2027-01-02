# `v21` 完整差分补丁包（2027-01-02）

本目录收录 **`v21`（原生 16 KiB · HyperOS 4 `OS4.0.4.0` · 黄金树极简双系统 · 居中纯白苹果 Logo · 0s BDS 秒启 · 永久根治重启/关机进 Fastboot）** 相对上游主线或 `v20` 的全部源码差分与精确组件 pin。

## 补丁清单

| 补丁文件 | 目标仓库 / 基线 | 核心内容 |
| :--- | :--- | :--- |
| `0001-unixnu-upstream-to-v21.patch` | `UniXNU`（基线 `upstream/main` `c2ed8a26`） | 16GB 扩容 + `#438/#441/#442/#444` + `#464/#465` 非缓存页刷线/Normal-NC + `#480` 5 项 Mesa Turnip 修复 + `#479` AppSync `application-identifier` 合成 |
| `0002-unixnu-sheng-v20-to-v21.patch` | `UniXNU-sheng`（基线 `v20` `7c9d94de`） | `BootReset.c` 永久清零 `SDAM48`（16K 页对齐安全映射）+ `#419` `FEAT_TLBIRANGE` + `#409` `AppleSmartBatteryPack`/`Bank` + `#415` USB Audio 预链接与 xHCI slot 390 ABI 守护 + `#416` 可选宽迟滞硬件旁路限流（融合 `#385` 三固件快充）+ 34 进程 `vmm-hide`（256→1024 B）+ OPPO `#548` Finder 分数缩放修复 + `sheng_dpu9_frontend.py` pin |
| `0003-darwinboot-apple-boot-logo.patch` | `DarwinBoot`（基线 `e27fa7b`） | 内嵌 202×240 抗锯齿原生纯白苹果 Logo（RLE 1,886 B）、移除右下角 24×24 绿块、`ExitBootServices` 后清纯黑并整帧刷入 PoC 缓存 |
| `0004-nativemetal-ad9c3c7-to-v21.patch` | `NativeMetal`（基线 `origin/main` `ad9c3c7`） | 叠加 `ir3_nosalu` VALU/常量分区与 `NMV2AirMemCache` IR3 内存 LRU 缓存（含主线 `#119/#143/#146/#156/#163/#164/#178/#179/#182/#190`） |
| `0005-gopframebuffer-pr37-wake-standby.patch` | `GopFramebuffer`（基线 `9c23b50`） | `#37` 硬件唤醒防残留 standby 状态修复 |
| `0006-shengufs-main-to-v21-macos-primary.patch` | `ShengUfs`（基线 `origin/main` `e66c36f`） | `#29` SCSI residual 校验 + `#30` 日志窗口防下溢 + 优先匹配双系统 `"macos"` GPT 分区（保留主线 `#26` 可配自旋阈值与 `#33`） |
| `0007-ath12kwifi-pr35-pr36.patch` | `Ath12kWifi`（基线 `v19` `b8a1ef0`） | `#36` 开放热点清旧 WPA 状态 + `#35` AWDL HWDP 同步回收、冷重启加速与 WoW/MHI M3 恢复（完整保留 802.1X） |
| `0008-qcomdwc3-pr10-usb-audio-ir2.patch` | `QcomDwc3`（基线 `origin/main` `7a21e1b`） | `#10` xHCI IR2 等时中断 `isochronousFilterInterrupt` 音频支持与生命周期加固（叠加主线 `#7` UCSI 主机保护） |
| `0009-qcomiris-main-to-v21.patch` | `QcomIris`（基线 `origin/main` `9ed2ac7`） | `#6` VideoToolbox 暂停会话保活 + `#8` HEVC Main/Main 10 能力汇报 + `#13` 固件超时恢复（叠加主线 `#7`） |
| `submodule-pins.json` | 全部 14 仓库 | `v21` 编译所用各子模块精确 Commit SHA 与提交说明 |

## 关键构建产物摘要

- `NativeAdrenoMetal.bundle`（16 KiB 页签名，339 条 `.nmir3` 缓存）：CDHash `bdba959e13d99c0974f3f2229d95c4264b918387`
- UEFI 静音加速内核（`scripts/patch_uefi_silent.py` 6 项补丁，含 `BdsDxe::BdsWait` 3s→0s + 苹果 Logo `DarwinBoot.efi`）：`v21-uefi-kernel-16k-silent-apple.bin`（`4,926,784` B）
- 配置文件：`configs/unixnu-v21-16k.toml`（`args` 987 B < 999 B）
- 本地验证镜像 SHA-256：
  - `boot_b-dualboot-OS4.0.4.0-v21.img`（`131,899,392` B）：`966ca383605ef502af93cbc6d38806944fa18861c44611afe47babdf15ab4fbe`
  - `sheng-huanmeng-16g-455g-v21.img`（`78,675,968` B）：`b67eeae6aa0d16bf7b2e6db129f89f3f79b9f33713f00233366ddcaff8d5d64d`
