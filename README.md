# Xiaomi Pad 6S Pro (`sheng`) 16GB RAM + 1TB 双系统黑苹果全套方案

本仓库记录并开源了 **小米平板 6S Pro（代号 `sheng`，骁龙 8 Gen 2 / Adreno 740，16GB 内存 + 1TB 存储）** 运行 **Android + macOS 27.3 (`26C5035r`) 双系统** 的完整调优方案、内核/驱动补丁、打包脚本与踩坑排查经验。

上游核心底座基于 [`zus12873/unixnu-huanmeng`](https://github.com/zus12873/unixnu-huanmeng)（幻梦整合分支，基于 `UniXNU` 主线）以及 [`KuriyamaMirai08/kShimC4sheng-3OS`](https://github.com/KuriyamaMirai08/kShimC4sheng-3OS) 双系统引导框架。

> **当前主线版本：`v21`（原生 16 KiB 页 · HyperOS 4 `OS4.0.4.0` 双系统 · 居中纯白苹果 Logo · 0s BDS 秒启 · 永久根治重启/关机进 Fastboot，2027-01-02 实机验证）**
> - **永久根治重启与关机再开机进 Fastboot**：定位到 UEFI `ShengPlatformSecLib` 每次启动均向 PMIC `SDAM48` 写入 `mode-bootloader (2)`，而日常启动时 `BootReset.c` 未映射 `saved_sdam_chn` 导致标志永不清零。`v21` 在 `BootReset.c` 改为 16 KiB 页对齐无条件预备通道，待 Data 卷挂载成功进 `launchd` 前立即清零 `SDAM48`（并保留重启/关机二次幂等清零）——早期崩溃仍安全进 Fastboot，正常重启/关机再开机均稳回黄金树双系统菜单。
> - **原生居中纯白苹果 Logo + 开机提速 3.0 秒**：在 `DarwinBoot` 内嵌 202×240 抗锯齿纯白苹果 Logo（RLE 仅 1,886 B）、移除右下角 24×24 绿块并在切出 MMU 前整帧刷入 PoC 缓存；[scripts/patch_uefi_silent.py](scripts/patch_uefi_silent.py) 升级至 **6 项 UEFI 补丁**，将 `BdsDxe::BdsWait` 死等的 `PcdPlatformBootTimeOut=3` 改为 `0` 直接砍掉 3 秒黑屏等待，选完 macOS 直接纯黑居中白苹果 + 底部读条无缝进桌面。
> - **三梯队稳定更新全量合入（剔除未完成/Draft 项）**：
>   - 图形与内存：`NativeMetal` 升至主线 `ad9c3c7`（`#119` 跨芯片 `MTLBinaryArchive`、`#163` NIR 优化、`#164` WebKit 沙盒缓存/sRGB MSAA/UBWC mip、`#156` 10-bit YCbCr、`#178/#179/#146/#182/#143/#190` + 3 笔本地调优，16K 签名 CDHash `bdba959e13d99c0974f3f2229d95c4264b918387`）；`UniXNU` 合入主线 `c2ed8a26` + `#464/#465/#479/#480`；`UniXNU-sheng #419`（SM8550 `FEAT_TLBIRANGE`）；`ArmCpu #18`。
>   - 电池、音频、无线与显示：`UniXNU-sheng #409`（`AppleSmartBatteryPack` + `Bank`）、`#415` + `QcomDwc3 #7/#10`（USB Audio 预链接与 xHCI slot 390 IR2 等时中断）、`#416`（可选宽迟滞硬件旁路限流，融合 `#385` 三固件 120W 快充）、`ShengUfs #26/#33/#29/#30`（保持 `macos` 优先）、`GopFramebuffer #37`、`Ath12kWifi #35/#36`、`QcomIris #6/#7/#8/#13`。
>   - 跨平板体验增强：`vmm-hide` 扩至 1024 B 覆盖 **34 个守护进程**（补齐 iCloud/日历/查找/App Store）；ADT `/chosen/text-fixups` 扩至 **7 条**（加入 OPPO `#548` Finder 分数缩放缩略图防 140% CPU 飙升）；启动参数保持 `platform-sleep=1 platform-sleep-psci=0 disp-standby=0`（短按电源键正常息屏且无 PSCI 深睡死机）。
>
> **快速导航**：[实机效果](#实机达成效果) · [单系统从零首装底座](docs/FIRST_TIME_INSTALL.md) · [从零编译与打包](docs/BUILD_GUIDE.md) · [组件精确版本](docs/COMPONENT_VERSIONS.md) · [刷机与回退](docs/FLASH_AND_RECOVERY.md) · [编译刷机十项铁律](docs/PITFALLS_CHECKLIST.md) · [双系统 UI 定制](dualboot/kshimc/README.md) · [v21 验证记录](docs/v21-verification.md) · [v20 验证记录](docs/v20-verification.md) · [CHANGELOG](CHANGELOG.md)
>
> **仓库与 Release 说明**：`main` 分支托管全部源码补丁、构建/打包脚本、配置和文档，**不上传 `.img` 大体积镜像（含设备专属 `VROOTKEY` / Data UUID 及系统固件）**；版本里程碑通过 [GitHub Releases](https://github.com/meqinxi-hub/mi6spro/releases) 发布完整补丁归档与 SHA-256 校验清单，镜像请按文档本地一键构建。

---

## 实机达成效果

| 项目 | 实机状态（`v21`，原生 16 KiB · HyperOS 4 `OS4.0.4.0`） |
| :--- | :--- |
| **页面与内存** | 原生 **16 KiB CPU 页**（`hw.pagesize=16384`），完整识别 **`15.03 GiB`**（`hw.memsize = 16,139,501,568`）+ `FEAT_TLBIRANGE`（`#419`） |
| **双系统菜单** | **黄金树极简中文 `kShimC4` 启动器**（`dualboot/kshimc/`）：仅保留 **macOS / Android / 重启 / 关机** 4 项，固定默认 10 秒进 macOS；活跃槽 `boot_b` 双系统（HyperOS 4 `OS4.0.4.0` + macOS `v21`）+ 备槽 `boot_a` 独立静音直启 macOS 兜底 |
| **白苹果秒启体验** | `DarwinBoot` 内嵌 202×240 抗锯齿纯白苹果 Logo（移除绿块）+ `scripts/patch_uefi_silent.py` **6 项补丁**（5 处静音 + `BdsDxe::BdsWait` 3s→0s 直省 3 秒），黄金树界面直接纯黑居中白苹果 + 底部读条无缝进桌面 |
| **重启/关机与纯净桌面** | `BootReset.c` 16K 对齐安全映射 + Data 挂载后清零 PMIC `SDAM48`，**重启与关机再开机均稳回双系统菜单不再掉 Fastboot**；配合 `scripts/enable_clean_boot.sh` 重启纯净进桌面不弹旧软件 |
| **磁盘空间** | **`455 GiB`** APFS Data 卷（适配 1TB 机型拆分 512GB 给 `macos` 分区，`ShengUfs #26/#33/#29/#30`，`macos` 分区优先） |
| **内核与认证** | `UniXNU` `e49f7556`（主线 `c2ed8a26` + `#464/#465/#479/#480` + `#461` Touch ID）+ `ArmCpu #18` + `AppleKeyStoreState` `609b1eb`（`#13/#14`）+ `NativeTouchID` `2ccaa14` + **34 进程 `vmm-hide`**（1024 B） |
| **快充、电池与 USB 音频** | `UniXNU-sheng` `c8e61186`（`#385` 三固件 120W 快充 + `#409` `AppleSmartBatteryPack`/`Bank` + `#416` 可选宽迟滞硬件旁路限流 + `#415` & `QcomDwc3 #7/#10` USB Audio 预链接与 IR2 等时音频 + 紧缩温控 CPU `82/88/93°C` / GPU `78/84/90°C` + 温和突发调度 + LPM 615MHz GPU） |
| **图形与显示** | **DPU 4 层硬件直扫合成**（`GopFramebuffer` `4191e03` 含 `#37` 唤醒防残留 standby）+ `Adreno740` `9bf9160`（`#47/#48`）+ **NativeMetal `2e59878`**（主线 `ad9c3c7` 含 `#119/#163/#164/#156/#178/#179/#146/#182/#143/#190` + `ir3_nosalu`/`NMV2AirMemCache`，16K 签名 CDHash `bdba959e13d99c0974f3f2229d95c4264b918387`，339 条缓存） |
| **无线与视频** | `Ath12kWifi` `08c570c`（`#24`–`#31` + `#35/#36` AWDL HWDP 同步回收 / MHI M3 恢复 / 开放热点，保留 802.1X）+ `awdl=1`；`QcomIris` `7cc880c`（`#4`–`#8` + `#13` 暂停保活 / HEVC Main10 / 超时恢复） |
| **息屏与待机防冻死** | `configs/unixnu-v21-16k.toml` 采用黄金组合 `platform-sleep=1 platform-sleep-psci=0 disp-standby=0`（短按电源键正常息屏且屏蔽 PSCI 深睡死机）；关闭已证冲突项 `dpu-ubwc=2`、`als=2`、`ufs_ah8=1`、`wifi_aspm=1` |
| **App 列表与访达优化** | ADT `/chosen/text-fixups` **7/7** 全部生效（含 `AppPredictionClient` 与 OPPO `#548` Finder 分数缩放缩略图防 140% CPU 飙升）；外放（`audio=4`）、USB 音频、Wi-Fi `WCN7850`、触控与蓝牙键盘均正常 |

---

## 核心踩坑与原理解析（为什么通用包在 16G+1T 双系统上会翻车？）

如果你直接拿社区或公开仓库的默认镜像刷进 **16GB + 1TB 双系统** 机器，通常会遇到下面 **6 个典型坑**，本仓库已逐一给出根治方案：

### 1. 双系统下 16GB 内存退化成 6.46GB
- **原因**：`kShimC` 的 `memory_overlay.c` 在接管设备树时只复制了 `/memory/reg`，剥离了 `/memory/ddr_size`；而 `sheng-uefi` 启动时检查 `/memory/ddr_size` 失败便在 `fv_base + 0x2590`（`cbz x0, bailout`）直接回退，只认 ~6.46 GB。
- **解法**：
  1. XNU 补丁 [0001-xnu-16gb-bootstrap-capacity.patch](patches/UniXNU/0001-xnu-16gb-bootstrap-capacity.patch)：将 `BOOTSTRAP_TABLE_SIZE` 从 `ARM_PGBYTES * 22` 扩至 `ARM_PGBYTES * 48`；
  2. UEFI 修补脚本 [patch_uefi_16gb.py](scripts/patch_uefi_16gb.py)：将 `sheng-uefi` 偏移 `0x2650` 处的 `0xb4ff6f40` 改为 `0x1400000f`（无条件跳过 `ddr_size` 检查），使 16GB 在 ABL 与 kShimC 下均稳定生效。

### 2. 双系统盘下报错 `root manifest rejected` / `offline scratch Data mount failed: 2`
- **原因**：
  1. 源码默认只搜索名为 `userdata` 的 GPT 分区，而双系统机器的 macOS 分区叫 `macos`；
  2. 自编内核内置的默认 `DATA_VOLUME_UUID` 与你平板上现有的 APFS Data 卷 UUID 不一致。
- **解法**：
  1. 应用 [0001-rootlayout-use-macos-partition.patch](patches/ShengUfs/0001-rootlayout-use-macos-partition.patch) 让 `ShengUfs` 挂载 `macos` 分区；
  2. 使用 [patch_kernel_vroot_uuid.py](scripts/patch_kernel_vroot_uuid.py) 同步 `VROOTKEY` 与平板当前的 APFS Data Volume UUID。

### 3. 开机黑屏卡死约 12 分钟才进桌面（但按音量键有小喇叭）
- **原因**：新版内核中，无 Apple SEP 安全芯片模式依赖设备树 `/defaults/insecure_hpr = 1`（或启动参数 `acm_fastsim=1`）。若沿用旧设备树，`SecurityAgent` 在登录阶段会等待不存在的 SEP 芯片，连续超时 **3 次 × 4 分钟 = 12 分钟**（`ACM error -536870185`）后才放行。
- **解法**：通过 [patch_adt.py](scripts/patch_adt.py) 向 ADT 写入 `/defaults/insecure_hpr=1`，并在 [configs/unixnu.toml](configs/unixnu.toml) 中保留 `acm_fastsim=1` 双保险，实现开机秒进桌面。

### 4. 升级 `huanmeng` 内核后平板没声音，且 `coreaudiod` 占满 CPU
- **原因**：`huanmeng` 升级了内核音频服务 ABI 与 HAL 插件协议，沿用旧版 `ShengAudio.driver` 会导致连接失败并让 `coreaudiod` 持续空转占用 ~95% CPU。
- **解法**：使用 `UniXNU-sheng/scripts/build-sheng-audio-hal.py` 重新编译 `arm64e-apple-macos27.0` 版 `ShengAudio.driver`，用 [repack_gpuaddon_audio.py](scripts/repack_gpuaddon_audio.py) 打进 `gpuaddon`，并用 [patch_trustcache.py](scripts/patch_trustcache.py) 将新 CDHash 写入 `trustcache`，同时在 `unixnu.toml` 设置 `audio=4`。

### 5. 在 macOS 里「重新启动」或「关机再开机」总是直接掉进 Fastboot
- **原因**：UEFI `ShengPlatformSecLib` 每次进 macOS 都会向高通 PMIC 电池供电寄存器 `SDAM48`（`0x7148`）写入 `mode-bootloader (2)` 作防砖保护；原版 `BootReset.c` 只有在带 `autoreset=<N>` 自动化测试参数时才映射 `saved_sdam_chn`，日常启动时 `saved_sdam_chn` 始终为 `NULL`，导致 `boot_reset_clear_bootloader()` 直接空返回，`SDAM48` 永久残留 `mode-bootloader`——无论点重启还是关机再按电源键都会被 ABL 拦进 Fastboot。
- **解法**：`v21` 在 `BootReset.c` 中新增 16 KiB 页对齐的 `boot_reset_prepare_sdam()` 无条件预备 SPMI 写通道，并在 `BootWatchdogPolicy.c`（Data 卷挂载成功、进 `launchd` 前）立即清零 `SDAM48`，同时在 `kPERestartCPU` / `kPEHaltCPU` 再次幂等清零——**早期崩了仍进 Fastboot 防砖，正常开机后的重启/关机再开机均稳回双系统菜单**（详见 [patches/v21/0002-unixnu-sheng-v20-to-v21.patch](patches/v21/0002-unixnu-sheng-v20-to-v21.patch)）。

### 6. 编译 XNU 时 `__PRELINK_TEXT` 段溢出
- **原因**：源码目录路径过长导致 `__FILE__` 字符串占用过多 `__cstring` 空间（超出 `0x1db750` 限制）。
- **解法**：应用 [0002-xnu-fmacro-prefix-map.patch](patches/UniXNU/0002-xnu-fmacro-prefix-map.patch)，添加 `-fmacro-prefix-map=$ROOT/.cache/xnu-work=xnu`。

### 7. ARMv8 硬件加密指令集未暴露（`FEAT_AES=0` / `PMULL=0` / `SHA1=0` / `SHA256=0`）
- **原因**：`osfmk/arm/commpage/commpage.c` 仅在定义了 `__ARM_V8_CRYPTO_EXTENSIONS__` 时置位这 4 项加密特性，而 `BCM2837` 目标未定义该宏，导致 Chrome/Electron/OpenSSL/SSH 全部回退纯软件加解密并显著发热。
- **解法**：应用 [0003-xnu-armv8-crypto-isar0.patch](patches/UniXNU/0003-xnu-armv8-crypto-isar0.patch)，在 `#else` 分支动态读取硬件寄存器 `ID_AA64ISAR0_EL1` 并同步设置 `commpage`（`kHasARMv8Crypto`）与 `sysctl`。

### 8. 温控策略与避坑：切勿向 ADT 注入 `SupportsSiriKey`
- **原因**：Apple Device Tree（ADT）中的所有属性均为原始字节流（`OSData`/`CFData`）。若向 ADT 根节点写入 `/SupportsSiriKey = <00000000>`，会覆盖 `HIDEventServiceProperties` 中原本的布尔值，导致 `com.apple.hiservices-xpcservice` 调用 `-[__NSCFData boolValue]` 连续崩溃并触发 launchd 320 秒限流（表现为整机假死）。
- **解法**：[patch_adt.py](scripts/patch_adt.py) 会主动剥离 ADT 根节点的 `SupportsSiriKey`（仅注入 `insecure_hpr=1` 与芯片名称）；温控保持上游 R12 默认曲线（CPU `90°C/95°C/110°C`，GPU `85°C/90°C/110°C`）。

### 10. 同时打开 3 个以上程序就卡死（`kern.maxvnodes` 撞墙）
- **原因**：上游 `board.toml` 为小内存机型把 `kern.maxvnodes` 设为 `32768`；Chrome / 微信 / Electron 类应用同时运行时 `kern.num_vnodes` 很快顶满，内核每次打开文件都要阻塞回收 vnode。16GB 机型完全可以放宽。
- **解法**：安装 [com.mi6spro.maxvnodes.plist](configs/com.mi6spro.maxvnodes.plist) 到 `/Library/LaunchDaemons/`（开机一次性执行 `sysctl -w kern.maxvnodes=98304`，不常驻）；实测开机后 `num_vnodes` 可达 8 万以上，不再卡死。

### 11. 网易云音乐 3.1.15 / WorkBuddy 等 Chromium(CEF/V8) 应用启动即崩（`SIGTRAP`，`x1=0x4000`）
- **原因（4K 时代）**：新版 V8 `ThreadIsolation` 硬断言动态库基址 16 KiB 对齐；4K 页内核下通过 dyld 对齐垫片解决。自 `v13` 起本机已切换为**原生 16 KiB 页**（`hw.pagesize=16384`），不再需要该垫片。
- **解法**：内核已自带 `macos-dyld-16k-image-alignment.patch`（拦截 dyld 的 `mach_vm_allocate` trap，把镜像基址按 16 KiB 对齐，不改 `getpagesize()`），4K 方案可在 `unixnu.toml` 启动参数加入 `dyld-align16k=1`（存档见 `configs/unixnu.toml`）。当前原生 16K 内核（`v13`–`v18.4`）天然满足该对齐要求。

### 12. 把第三方 v9 包的用户态组件嫁接到你自己的稳定内核上
- 直接刷别人打的整包会丢 `VROOTKEY`/Data UUID、覆盖 `unixnu.toml` 与 ADT，开机必挂。正确做法：保留自己的内核/ADT/toml，只用 [merge_gpuaddon_extras.py](scripts/merge_gpuaddon_extras.py) 合并对方 `gpuaddon` 里的新增组件（自动剔除旧 m2v ShaderCache plist）并取 `trustcache` 并集。

### 9. macOS 27.3 内核开发态跟踪 / UBSan 开销与离线着色器缓存预热
- **原因**：默认 `DEVELOPMENT` 内核带有 `IOTRACKING` / `IOKITSTATS` / `LOCK_STATS` / `CONFIG_IOTRACE` 与完整 UBSan 开销；同时若未在编译 `NativeAdrenoMetal.bundle` 时提供 macOS 27.3 核心框架 `*.metallib`，`air_cache_entries` 为 0。
- **解法**：
  1. 应用 [0004-macos-perf-strip-dev-overhead.patch](patches/UniXNU/0004-macos-perf-strip-dev-overhead.patch)（上游 `UniXNU` PR #366）并以 `CONFIG_XNU_UBSAN_MINIMAL_RUNTIME="DEBUG"` 编译内核；
  2. 将 `NativeMetal` 升级至上游 `aaaa1f9b`（PR #73），从实机提取桌面核心框架 `*.metallib` 传入 `build-native-metal-plugin.py --os-root` 离线预编译 308 条 `.nmir3` 缓存并清理旧版 `m2v` `Shader Cache.app`。

### 13. 待机耗电优化与已验证避坑（v11-clean）
- **原因**：PR #183 的待机省电开关默认全部为 `0`，且 macOS 27.3 存在 350ms 电源键防抖导致短按电源键无法触发真休眠，同时蓝牙/USB 控制器待机未静默。
- **解法**：
  1. 应用 [0004-sleep-suite-pr154-pr189-pr190.patch](patches/UniXNU-sheng/0004-sleep-suite-pr154-pr189-pr190.patch) 并同步 `QcomDwc3` 至 `aba651f`（短按电源键真休眠 + 蓝牙/USB 睡眠静默与唤醒恢复）；
  2. 安装 [com.mi6spro.tune.plist](configs/com.mi6spro.tune.plist) 到 `/Library/LaunchDaemons/`，开机自动启用 `kern.unixnu_panel_bias_sleep=1`（熄屏断面板偏置电）、`kern.unixnu_wifi_sleep_off=2`（Wi-Fi MHI M3）、`kern.unixnu_charge_limit=80`；**`kern.unixnu_ufs_ah8=0`**（设 `1` 实为 1ms 自动休眠，会导致 7 分钟 3.3 万次休眠 / 229 次超时 / 桌面假死）；**`kern.unixnu_wifi_aspm=0`**（避免与 `awdl` 并发时 `en0` 全连接 `retransmission timeout drop`）；
  3. **避坑**：切勿开启 `kern.unixnu_sleep_psci=1`（易触发 SM8550 集群挂起看门狗复位进 fastboot）或 `gpu-ifpc=1`（易在桌面首次合成时挂死 GPU）；同步 `VROOTKEY` 时务必复制完整 **395 字节** `_verified_root_key` 公钥块。

### 15. 最大教训：v16 全系列“无报错回 Fastboot”的真凶是漏换 395 字节 `VROOTKEY`
- **现象**：从 `v16` 到 `v16-fix`、早期 `v17`，每次刷入都是进度条出不来或读几秒直接退回 Fastboot，`/Library/Logs/DiagnosticReports` 里一个 panic 文件都没有。之前一度误判为 `Adreno740#45`、`NativeMetal#122` 或 `#438` 不兼容。
- **真正根因**：反重力在 `v15` 构建时手动把参考内核的 **395 字节 `VROOTKEY`（`_verified_root_key`）** 拷进了新内核，而后续 `v16` 系列的打包命令**全部漏掉了这一步**！内核因此使用默认占位公钥校验平板 UFS 上签名的 root policy，认证失败直接硬件复位。
- **实证**：补齐 395 字节 `VROOTKEY` 后，`v18` 把之前所有“被判死刑”的 `#45`、`#122`、`#438` 连同 80+39 个上游提交全部合进去，依然稳定运行（`v18.4` 实机在用）。
- **根治工具**：使用本仓库的 [build_v18_4_images.py](scripts/build_v18_4_images.py)，把 VROOTKEY、UUID、HMAC（`UNIXNU_XNU_ARCH=arm64e`）全部做成强制断言步骤。

### 16. 电源与热管理（`v18.4`）与常见 sysctl 误区
- **macOS 热压力服务已内建**：`UniXNU-sheng/package/ThermalLevel.cpp` 本身就实现了和一加 `erhai-thermald` 等价的 `AppleSMCSensorDispatcher`（`mTPL`）+ IOPMrootDomain 热压力上报，只是默认关。`v18.4` 启动参数加上 `thermal=1 thermal-level=1` 即激活 `thermalmonitord`。
- **低电量模式直接联动驱动 LPM**：执行 `sudo pmset -b lowpowermode 1`（电池低电量模式）即可触发 `kIOPMSettingSilentRunningKey` → `ShengPowerPolicy` → 驱动低功耗模式（CPU d1≤1.6GHz / X3≤1.8GHz、关 turbo、GPU ≤475MHz、关 `display_wake`、Wi-Fi 进 PS）。实机运行抖音时开启后 CPU 温度快速下降约 8–18°C。
- **频率监控口径**：高通 LMh 启用时，`kern.unixnu_cpufreq` 的 **`vote_khz` 才是软件请求的 OPP 频率**，`state_khz`（`0x20` 寄存器）是 LMh 硬件允许的上限——部分监控工具显示 `state_khz` 会偏高。
- **参数单位陷阱**：
  - `kern.unixnu_ufs_ah8` 单位是**毫秒**，写 `1` 是 1ms 休眠，会引发 UFS 超时风暴（保持 `0`）；
  - `kern.unixnu_sleep_psci` 是 **PSCI 原始状态码**（只支持 `0` 或 `0x40000004`），**千万不要写 `1`**；
  - `platform-sleep` 在内核 `PE_builtin_boot_args` 内建默认是 `=1`，若不想让它自动休眠，需要在 `unixnu.toml` 里**显式写 `platform-sleep=0`**（不写不会关）。

### 17. `v20` 实战避坑：HyperOS 4 槽位切换、`slot-successful:b` 重启回 Fastboot 与无刷屏静音启动
- **A/B 槽位 `slot-successful:b: no` 导致 macOS 重启掉 Fastboot**：升级 HyperOS 4 后活跃槽位切至 `_b`；若在 Fastboot 执行 `fastboot set_active b`，高通 A/B 机制会把 `slot-successful:b` 重置为 `no` 并开启启动倒计数，而 macOS 不会调用 Android `bootctrl` 写回成功标记，倒计数耗尽后重启就会被 ABL 拦进 Fastboot。**解法**：刷入 `boot_b` 后不再重复执行 `set_active b`，进一次澎湃 OS 4 桌面即可永久把 `slot-successful:b` 置为 `yes`。
- **macOS 下用 `clang + ld.lld` 编译 `kShimC4` 必须保留 `.relas`**：`ld.lld` 同时传 `-shared -static` 会把 `.relas` 裁成 0 条（导致裸机动态加载解引用指针直接崩溃进 Fastboot）。需去掉 `-static` 并传 `-Wl,-shared -Wl,-z,notext`（产出 ~1,519 条 `R_AARCH64_RELATIVE`），同时使用 `llvm-ar --format=gnu` 避免 macOS BSD 归档格式导致链接失败（详见 [dualboot/kshimc/README.md](dualboot/kshimc/README.md)）。
- **macOS 重启后旧软件自动弹窗**：系统自带 `/Library/LaunchAgents/org.unixnu.sheng-session-restorer.plist`（`--manage-tal`）会在登录后自动恢复旧应用。运行 [scripts/enable_clean_boot.sh](scripts/enable_clean_boot.sh) 停用该服务并锁定空 `com.apple.loginwindow.<UUID>.plist` 即可彻底纯净启动。

### 14. 原生 16K (`v13` → `v14`) 踩坑与稳定底座
- **16K `vm_compression_limit`**：4K 的 `1048576` 在 16K 页下等于 16 GiB 会撑爆 `kernel_map`（`vm_kern.c:3241` panic），必须设为 **`163840`**（2.5 GiB）。
- **`Apps.app` 缺失用户 App 与 Safari**：需要更新 ADT `/chosen/text-fixups` 补齐 3 条新补丁（含 `AppPredictionClient` `dyld_shared_cache_arm64e.11+0x7389ac4`），同时保留 16GB `darwinboot-memory-size = 0x340000000`。
- **`als=2` / `dpu-ubwc=2` / `platform-sleep=1` / `disp-standby=3` / `awdl=1`**：实机均触发冲突或不稳（Wi-Fi 拉挂 / 120Hz 掉帧 `fence_waits=88.3%` / 间歇冻死），`v14` 均已关闭。
- **`NativeMetal#87`**：在实机导致 `WindowServer` 126% CPU 卡死；`v14` 固定 `cb6ca42` + `#83` + `#86`。
- **双系统 `boot_a` 打包**：必须保留末尾 392 字节 `KPMF` 尾表并更新 `+0x108` 为 ramdisk 长度，否则双系统启动器消失；使用 [pack_boot_images.py](scripts/pack_boot_images.py) 与 [verify_boot_images.py](scripts/verify_boot_images.py) 避免手工失误。
- **Electron/Chromium 已知问题**：抖音看视频花屏、B 站 `Helper (GPU)` 卡内核 `U` 态（已提上游 `NativeMetal#90` / `UniXNU-sheng#256` / `unixnu-huanmeng#2`）。
- **重启小技巧**：`fastboot reboot` 后先拔掉 USB-C 数据线再进 macOS，避免 `QcomDwc3Xdci` 枚举卡住。

---

## 仓库目录结构

```text
mi6spro/
├── README.md                                  # 本说明文档（当前主线 v21）
├── CHANGELOG.md                               # 版本变更记录（v18.4 → v18.6-cool → v19 → v20 → v21）
├── configs/
│   ├── unixnu-v21-16k.toml                    # 当前实机 v21 启动配置（platform-sleep=1, platform-sleep-psci=0, disp-standby=0, timeout=0）
│   ├── unixnu-v20-16k.toml                    # v20 历史配置
│   ├── unixnu-v19-16k.toml                    # v19 历史配置
│   ├── unixnu-v18.6-cool-16k.toml             # v18.6-cool 历史配置
│   ├── unixnu-v18.4-16k.toml                  # v18.4 历史配置
│   ├── com.mi6spro.maxvnodes.plist            # 开机把 kern.maxvnodes 提到 98304
│   └── com.mi6spro.tune.plist                 # 开机省电参数（ufs_ah8=0, wifi_aspm=0 等）
├── dualboot/
│   └── kshimc/                                # 黄金树极简中文 kShimC4 双系统 UI 源码与壁纸
│       ├── menu_atlas.h                       # 4 项极简界面（macOS / Android / 重启 / 关机）
│       ├── sheng_answers_defconfig            # 中文 + 固定默认 10 秒启动 macOS
│       ├── atlas_wallpaper.jpg                # 2400x1600 基线 4:2:0 黄金树壁纸（304 KB）
│       ├── build_runtime.py                   # 支持 KSHIM_TOOLCHAIN_PREFIX 的构建脚本
│       └── README.md                          # clang + ld.lld 裸机编译与 .relas 审计指南
├── docs/
│   ├── FIRST_TIME_INSTALL.md                  # 单系统 16GB+1TB 从零分区与首装底座指南（解决首次 VROOTKEY / UUID）
│   ├── PITFALLS_CHECKLIST.md                  # 实机踩坑总结：编译与刷机 10 条铁律
│   ├── COMPONENT_VERSIONS.md                  # 当前 v21 精确源码 commit、子模块 pin 与镜像哈希
│   ├── BUILD_GUIDE.md                         # 从零编译与一键打包指南
│   ├── FLASH_AND_RECOVERY.md                  # HyperOS 4 (boot_b) 刷机、slot-successful:b 与回退指南
│   ├── UPSTREAM_TRACKING.md                   # 上游基线、Open PR 合入状态与避坑清单
│   ├── v21-verification.md                    # v21 实机验证记录（SDAM48 根治 + 白苹果 Logo + 0s BDS + 三梯队更新）
│   ├── v20-verification.md                    # v20 历史验证记录
│   ├── v19-verification.md                    # v19 历史验证记录
│   ├── v18.6-cool-verification.md             # v18.6-cool 历史验证记录
│   └── v18.4-verification.md                  # v18.4 历史验证记录
├── patches/
│   ├── v21/                                   # 当前 v21 完整差分补丁（9 个仓库差分 + submodule-pins.json）
│   ├── v20/                                   # v20 历史补丁
│   ├── v19/                                   # v19 历史补丁
│   ├── v18.6-cool/                            # v18.6-cool 历史补丁
│   ├── v18.4/                                 # v18.4 历史补丁
│   └── ...                                    # 早期通用历史补丁
└── scripts/
    ├── patch_uefi_silent.py                   # 6 处 UEFI 补丁（5 处静音 + BdsDxe::BdsWait 3s→0s 提速 + 递归 VolInfo 校验）
    ├── enable_clean_boot.sh                   # macOS 纯净桌面启动脚本（停用 session-restorer + 锁定 loginwindow）
    ├── build_v18_4_images.py                  # 端到端打包（强制 VROOTKEY/UUID/HMAC/text-fixups/双镜像）
    ├── patch_kernel_vroot_uuid.py             # 修补完整 395B VROOTKEY 与 APFS Data UUID
    ├── patch_chosen_text_fixups.py            # 无损更新 /chosen/text-fixups（默认 v21 7 条配置）
    ├── patch_adt.py                           # 注入 insecure_hpr=1、芯片名与 text-fixups
    ├── patch_trustcache.py                    # 向 trustcache 写入新驱动 CDHash
    ├── pack_boot_images.py                    # 打包双镜像
    ├── verify_boot_images.py                  # 校验镜像结构一致性
    ├── repack_gpuaddon_audio.py               # 替换 NGPUADD2 中的 Metal/Audio 驱动
    ├── merge_gpuaddon_extras.py               # 裁剪 gpuaddon 旧条目 + 合并 trustcache
    └── patch_uefi_16gb.py                     # 修复 kShimC 下 16GB 内存检测
```

---

## 已知硬件限制（当前 `v21` 实机状态）

- **麦克风录音自检未通过**：外放正常；内核虽已合入麦克风默认 2ms 周期（`#273`），但本机 ADSP capture 自检仍报 `status=2`（`capture: st=-12`），麦克风输入暂不可用。
- **前后摄像头**：上游摄像头源码（`QcomCamera` / Virtual UVC）和 `__NATIVE_RODATA` 修复已在 `v18.4` 编进内核，但默认参数未开启 `cam=1`（未经实机成像调优，暂不建议开启）。
- **陀螺仪自动旋转**：`#326` 的加速度计与旋转代码已编进内核，但 `als` / `orient` 默认关闭（避开传感器 FastRPC 冲突），日常固定横屏使用。
- **真机 60Hz 面板切换**：`vsync=120 vsync-fixed=1` 保持 120Hz；`#301` 的真 60Hz 面板时序未默认合入。
- **架构提醒**：本机运行原生 **ARM64 (`arm64e`)** 版 macOS，安装软件请下载 **Apple Silicon / M 系列 / Universal** 版本。

---

## 致谢

- [`UniXNU`](https://github.com/UniXNU) 各官方仓库（含上游社区贡献者提交的 arm64e 内核修复、电源/休眠、电池温控、Wi-Fi 802.1X、NativeMetal 与 Adreno740/GopFramebuffer 驱动）
- [`zus12873/unixnu-huanmeng`](https://github.com/zus12873/unixnu-huanmeng)（幻梦，早期原生 Metal 整合、E 核调度、图标缓存与热管理贡献）
- 同平台电源设计参考：[一加平板 2 Pro `yzddmr6/onepluspad-2pro-macos`](https://github.com/yzddmr6/onepluspad-2pro-macos)（低电量模式与热压力桥接思路验证）
- [`KuriyamaMirai08/kShimC4sheng-3OS`](https://github.com/KuriyamaMirai08/kShimC4sheng-3OS)（`sheng` 图形化多系统引导框架）
