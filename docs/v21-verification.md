# `v21` 实机验证与适配记录（2027-01-02）

## 1. 三大核心体验修复与验证结果

| 项目 | 根因与实施方案 | 验证状态 |
| :--- | :--- | :--- |
| **彻底根治 macOS 重启 / 关机再开机掉 Fastboot** | UEFI `ShengPlatformSecLib` 每次启动均向 PMIC `SDAM48`（`0x7148`）写入 `mode-bootloader (2)`，而原 `BootReset.c` 仅在 `autoreset=<N>` 时才映射 `saved_sdam_chn`，日常启动 `saved_sdam_chn == NULL` 导致重启与关机均无法清零 `SDAM48`。现改为在 `boot_reset_install_platform()` 以 **16 KiB 页对齐安全映射** 预备通道，待 UFS/APFS/Data 挂载完成进入 `launchd` 前（`BootWatchdogPolicy.c`）立即清零 `SDAM48`，同时保留 `kPERestartCPU`/`kPEHaltCPU` 二次幂等清零。 | **实机 PASS**（早期崩溃仍安全进 Fastboot；正常重启/关机再开机均稳回双系统菜单） |
| **原生居中纯白苹果 Boot Logo（消除空白读条与末段闪屏）** | 在 `DarwinBoot`（`DarwinBoot.c` / `AppleLogo.h`）内嵌 202×240 抗锯齿原生白苹果 RLE（仅 1,886 B），并在 `Entry.S` 移除右下角 24×24 绿色方块、在切出 MMU 前整帧刷入 PoC 缓存。 | **实机 PASS**（选完 macOS 直接纯黑居中白苹果 + 底部读条，全程无闪烁、无绿块） |
| **双系统 → macOS 开机提速 3.0 秒** | `scripts/patch_uefi_silent.py` 新增第 6 项补丁，将 `BdsDxe::BdsWait` 的 `PcdPlatformBootTimeOut=3`（`mov w23, #3`）改为 `0`（`mov w23, #0`），直接砍掉 3 秒死等并消除底部 `[Volume Up] Boot Manager` 提示，配合 `FEAT_TLBIRANGE` 与 `ShengUfs #26` 进一步提速。 | **实机 PASS**（递归 `VolInfo` 0 错误，开机速度肉眼可见加快） |

## 2. 上游三梯队稳定更新与宿主测试验证

| 类别 | 合并项 | 宿主测试 / 审计结果 |
| :--- | :--- | :--- |
| **GPU / NativeMetal** | `NativeMetal` `origin/main` `ad9c3c7`（`#119` `MTLBinaryArchive`、`#163` NIR 优化、`#164` WebKit 沙盒缓存/sRGB MSAA/UBWC mip、`#156` 10-bit YCbCr、`#178/#179/#146/#182/#143/#190`）+ 3 笔本地调优（`ir3_nosalu` + `NMV2AirMemCache`） | 16 KiB 严格签名 PASS，339 条 `.nmir3` 缓存，CDHash `bdba959e13d99c0974f3f2229d95c4264b918387` |
| **内核与内存管理** | `UniXNU` `upstream/main` `c2ed8a26`（`#486/#482/#460`）+ `#464/#465`（非缓存页刷线/Normal-NC）+ `#480`（5 项 Turnip 修复）+ `#479`（AppSync）+ `UniXNU-sheng #419`（SM8550 `FEAT_TLBIRANGE`）+ `ArmCpu #18` | 原生 16K 完整编译与 prelink PASS（`--page-size 16384`） |
| **电池、快充与 USB 音频** | `UniXNU-sheng #409`（`AppleSmartBatteryPack` + `Bank`）+ `#415` + `QcomDwc3 #7/#10`（USB Audio 预链接 + xHCI slot 390 IR2 等时中断）+ `#416`（可选宽迟滞硬件旁路限流，融合 `#385` 三固件快充） | `battmgr_host` **33,594 checks PASS**；`charge_hysteresis_host` **1,217 + 27 checks PASS**；`test-usb-xhci-abi.py` **7/7 PASS**；`QcomDwc3` 宿主测试 **全 PASS** |
| **存储、无线、显示与解码** | `ShengUfs #26/#33/#29/#30`（保持 `"macos"` 第一优先级）；`GopFramebuffer #37`（唤醒防残留 standby）；`Ath12kWifi #35/#36`（AWDL HWDP 同步回收 + MHI M3 恢复 + 开放热点，保留 802.1X）；`QcomIris #6/#7/#8/#13` | `ShengUfs CompletionWait` PASS；`GopFramebuffer.patch` `F=0` 无模糊干净应用 |
| **系统体验（借鉴隔壁平板）** | `vmm-hide` 缓冲区扩至 1024 B 覆盖 **34 个守护进程**（iCloud/日历/查找/App Store）；ADT `/chosen/text-fixups` 新增第 7 条 `Finder,70cbc8,68f90737,cbffff17`（OPPO `#548` 分数缩放缩略图防 140% CPU 飙升） | `check-vmm-hide-policy-host.py` ASan/UBSan PASS（34 项 / 411 of 1023 B） |
| **明确跳过的未完成/高风险项** | `GopFramebuffer #36`（缺板级后端）、`UniXNU #475`（Draft 27.3.1）、NPU/Metal 4 ML（`#365/#400/#402`、`#168-#170`）、PSCI 深睡/USB 断电（`ArmCpu #19`、`QcomDwc3 #9`）、A6xx 系列（`NativeMetal #191-#194`）、`ShengUfs #31/#32`、`QcomIris #10` | 未合入，避免引入回退 |

## 3. 30 项端到端回环验证与镜像哈希

| 产物 | 文件名 | 大小 | SHA-256 |
| :--- | :--- | :--- | :--- |
| **`boot_b`（主槽，黄金树中文双系统 + HyperOS 4 `OS4.0.4.0` + 静默白苹果 0s-BDS `v21`）** | `boot_b-dualboot-OS4.0.4.0-v21.img` | `131,899,392` B | `966ca383605ef502af93cbc6d38806944fa18861c44611afe47babdf15ab4fbe` |
| **`boot_a`（备槽，静默白苹果直进 macOS `v21` 兜底）** | `sheng-huanmeng-16g-455g-v21.img` | `78,675,968` B | `b67eeae6aa0d16bf7b2e6db129f89f3f79b9f33713f00233366ddcaff8d5d64d` |
| **静音加速白苹果 UEFI 内核** | `v21-uefi-kernel-16k-silent-apple.bin` | `4,926,784` B | 含 16GB 内存补丁（`0x2650`）+ 5 项静音 + `BdsWait 0s` + 202×240 白苹果 `DarwinBoot.efi` |
| **4 MiB 自定义 `kShimC4` 运行时** | `kShimC.bin`（1,519 条 `R_AARCH64_RELATIVE`） | `4,194,304` B | `702300f3fa742cca4284eece51089850ae4c47715e41bb4df08bc96b4ea970bf` |
| **启动配置** | `configs/unixnu-v21-16k.toml` | `args` 987 B (< 999 B) | `platform-sleep=1 platform-sleep-psci=0 disp-standby=0`（短按电源键息屏 + 无 PSCI 深睡死机） |
