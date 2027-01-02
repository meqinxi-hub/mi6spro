# 当前实机在用版本：`v21`（原生 16 KiB · HyperOS 4 `OS4.0.4.0` · 黄金树双系统 · 白苹果 0s 秒启）组件清单

> 当前生产/日用主线为 **`v21`**（`2027-01-02` 构建并刷入 `boot_b` + `boot_a` 实机验证，详见 `docs/v21-verification.md`、`patches/v21/README.md` 与 `patches/v21/submodule-pins.json`）。
> 历史版本（v11 4K、v13、v14、v15、v18.4、v18.5、v18.6-cool、v19、v20）见下文与 `CHANGELOG.md`。

---

## `v21` 核心组件精确版本（2027-01-02）

| 组件 | 精确 Commit / 版本 | 核心更新 |
| :--- | :--- | :--- |
| `UniXNU` | `e49f7556` | 合入 `upstream/main` `c2ed8a26`（`#486/#482/#460`）+ `#464/#465` 非缓存页刷线/Normal-NC + `#480` 5 项 Turnip 修复 + `#479` AppSync，pin `ArmCpu`/`GopFramebuffer`/`NativeMetal`/`DarwinBoot` |
| `UniXNU-sheng` | `c8e61186` | `BootReset.c` 16K 页对齐永久清零 `SDAM48` + `#419` `FEAT_TLBIRANGE` + `#409` `AppleSmartBatteryPack`/`Bank` + `#415` USB Audio 预链接与 xHCI slot 390 + `#416` 可选宽迟滞旁路限流（融合 `#385` 三固件快充）+ 34 进程 `vmm-hide`（1024 B）+ OPPO `#548` Finder 修复 |
| `DarwinBoot` | `9331c3bf` | 居中 202×240 抗锯齿纯白苹果 Boot Logo RLE（1,886 B）+ 移除右下角绿块 + 切出 MMU 前整帧刷入 PoC 缓存 |
| `NativeMetal` | `2e598781` | 基于 `origin/main` `ad9c3c7`（`#119/#143/#146/#156/#163/#164/#178/#179/#182/#190`）+ 3 笔本地调优（`ir3_nosalu` VALU/常量分区 + `NMV2AirMemCache` LRU），16 KiB 签名 **CDHash `bdba959e13d99c0974f3f2229d95c4264b918387`**，339 条 `.nmir3` 缓存 |
| `ArmCpu` | `eac4e926` | 同步 `origin/main`（`#18` 将 `ARMCPU_SPI_SLOTS` 由 24 扩至 64） |
| `GopFramebuffer` | `4191e033` | 基于 `9c23b50` 合入 `#37`（硬件唤醒防残留 standby 状态） |
| `ShengUfs` | `a341591e` | 基于 `origin/main` `e66c36f`（`#26/#33`）+ `#29/#30` + 双系统 `"macos"` GPT 分区第一优先级 |
| `Ath12kWifi` | `08c570cc` | 合入 `#36`（开放热点清旧 WPA）+ `#35`（AWDL HWDP 同步回收 / 冷重启 / MHI M3 与 WoW 恢复），保留 802.1X |
| `QcomDwc3` | `78096c89` | 基于 `origin/main` `7a21e1b`（`#7`）+ `#10`（xHCI IR2 `isochronousFilterInterrupt` USB 音频与生命周期加固） |
| `QcomIris` | `7cc880c0` | 基于 `origin/main` `9ed2ac7`（`#7`）+ `#6/#8/#13`（暂停会话保活、HEVC Main10、超时恢复） |
| `Adreno740` / `AppleKeyStoreState` / `NativeTouchID` / `QcomCamera` | `9bf9160` / `609b1eb` / `2ccaa14` / `96de4b5` | 继承 `v20` 稳定基线 |
| `kShimC4` 自定义运行时 | 4 MiB（`702300f3...`） | 黄金树中文 4 项极简界面（`dualboot/kshimc/`），固定默认 10 秒启动 `macOS`，1,519 条 `R_AARCH64_RELATIVE` |
| 静音加速白苹果 UEFI | `v21-uefi-kernel-16k-silent-apple.bin`（`4,926,784` B） | `scripts/patch_uefi_silent.py`（5 处静音 + 第 6 项 `BdsDxe::BdsWait` 3s→0s）+ 202×240 白苹果 `DarwinBoot.efi` + 16GB 内存补丁（`0x2650`） |
| ADT `/chosen/text-fixups` | `19,532` B（7 条） | 6 条基线 + 第 7 条 `Finder,70cbc8,68f90737,cbffff17`（OPPO `#548`） |
| 最终 `boot_b` / `boot_a` | `131,899,392` B / `78,675,968` B | SHA256 `966ca383605ef502...` / `b67eeae6aa0d16bf...`（配置 `configs/unixnu-v21-16k.toml`，`args` 987 B） |

---

## 历史版本 `v20` 核心组件精确版本（2027-01-01）

| 组件 | 精确 Commit / 版本 | 核心更新 |
| :--- | :--- | :--- |
| `UniXNU` | `bc21736e` | 基于 `v19`（`864b6aff`），pin `AppleKeyStoreState #14`（`609b1eb`） |
| `UniXNU-sheng` | `7c9d94de` | 合入 `#385`（`96bfd4a`：支持 `OS4.0.24` / `OS4.0.4.0` / `OS1.0.1.0` 三固件 `battmgr` 快充自适应）+ `ShengChargeAuth.host_role_sent` 兼容修复 + `v19` DPU 4 层直扫与温和突发调频 |
| `ShengUfs` | `43b6abb` | 合入 `#29/#30`（SCSI residual 校验 + 日志窗口防下溢），保留双系统 `"macos"` GPT 分区 |
| `QcomIris` | `766752f` | 合入 `#13`（固件初始化超时/拒绝自动恢复）+ `#4/#5/#8` |
| `NativeTouchID` | `2ccaa14` | 合入 `#2/#3`（修复新录入指纹默认名称与用户态集成） |
| `AppleKeyStoreState` | `609b1eb` | 合入 `#14`（无密码 keybag 可选上报已解锁状态）+ `#13` selector 42 |
| `NativeMetal` | `86303fe` | 基于 `2ff51c4` + `#134/#157/#117/#152`（IR3 内存 LRU 缓存），16 KiB 签名 CDHash `0a6f4b8cbab2faadfb06543bd3fa88c5511d6a12`，339 条缓存 |
| `Adreno740` / `GopFramebuffer` / `Ath12kWifi` / `QcomCamera` | `9bf9160` / `9c23b50` / `b8a1ef0` / `96de4b5` | 继承 `v19` 已验证全量稳定驱动 |
| `kShimC4` 自定义运行时 | 4 MiB（`702300f3...`） | 黄金树中文 4 项极简界面（`dualboot/kshimc/`），固定默认 10 秒启动 `macOS`，1,519 条 `R_AARCH64_RELATIVE` |
| 静音 UEFI 内核 | `v12-uefi-kernel-16k-silent.bin`（`4,925,160` B） | `scripts/patch_uefi_silent.py`（5 处静音补丁，零代码刷屏、零小代码框、零 `[Si]` Logo、零二级菜单） |
| 最终 `boot_b` / `boot_a` | `131,784,704` B / `78,561,280` B | SHA256 `160c90eae5f3abbd...` / `2a6589f224310cce...`（配置文件 `configs/unixnu-v20-16k.toml`） |

---

## 0. 历史版本 `v19` 核心组件精确版本（2026-12-30）

| 组件 | 精确 Commit / 版本 | 核心更新 |
| :--- | :--- | :--- |
| `UniXNU` | `864b6aff`（基于上游 `bd69c18`） | `#450/#452/#461`（Touch ID 运行时、`PowerLog` 重启、跨容器 APFS）+ 16GB 扩容与 `#438/#441/#442/#444` |
| `UniXNU-sheng` | `4219d31`（基于上游 `d08f67e`） | DPU 4 层直扫（`#355/#359/#370`）、Touch ID（`#353/#354`）、120W 原生快充修复、紧缩温控（CPU `82/88/93°C` / GPU `78/84/90°C`）、温和突发 CPU 调度与 LPM 615MHz GPU |
| `NativeMetal` | `86303fe`（基于上游 `2ff51c4`） | `#137/#138/#140/#144/#145/#153/#155` + `#134/#157/#117/#152`（IR3 内存 LRU 缓存），16 KiB 签名 CDHash `0a6f4b8cbab2faadfb06543bd3fa88c5511d6a12`，339 条缓存 |
| `Adreno740` | `9bf9160` | 完整同步主线（含 `#47/#48` 死抢占恢复与 UBW4/UBW0 生命周期修复） |
| `GopFramebuffer` | `9c23b50` | 完整同步主线（含 `#31/#32/#33` + 4 层 DPU 直扫与 `CursorPlane=3`） |
| `AppleKeyStoreState` | `25b0619` | 完整同步主线（含 `#13` BioUnlock 与 selector 42 Apple 账户密码校验修复） |
| `Ath12kWifi` | `b8a1ef0` | 同步主线 `247804b`（`#28/#31` 崩溃恢复），保留 802.1X / AWDL / STA 省电 |
| `QcomIris` | `9021f11` | `#4/#5` + `#8`（VideoToolbox HEVC Main / Main 10 硬解能力汇报） |
| `QcomCamera` | `96de4b5` | `#1`（ISP 色彩管线与 BT.709 输出） |
| `NativeTouchID` | `efd6177` | 官方 Mesa Touch ID 守护进程仓库 |
| `ShengUfs` | `a097c09` | 双系统专用 `"macos"` GPT 分区 |
| 最终 `boot_a` / `boot_b` | `129,687,552` B / `78,561,280` B | SHA256 `50a280285711d65b...` / `4da6f62cfc385b69...`（配置文件 `configs/unixnu-v19-16k.toml`） |

---

## 1. 历史基线 `v18.4` 源码提交与二进制哈希

### 本机源码树精确 HEAD

| 仓库 | 分支 | 精确 Commit |
| :--- | :--- | :--- |
| `UniXNU` | `v18-full-16k` | `b13984ad358ae0dc98e65f9d7ae4f993c7d2d0ea` |
| `UniXNU-sheng` | `v18-full-16k` | `aaf0e3fe52637394bf95d861836fe2b27d396725` |
| `NativeMetal` | `v18-full-16k` | `635fdae29b1cb46f6d29cb2a75a733f9ffcf94fb` |

### 各核心组件及子模块版本

| 组件 | Commit / 版本 | 说明 |
| :--- | :--- | :--- |
| `UniXNU` 内核主体 | `b13984ad`（上游 `ef97191f` + 39 个提交合并） | 含 #435 8 个 arm64e 通用补丁、#435 之后的 `__NATIVE_RODATA`/SMBFS prelink、#441 `TouchCoalesce`、#442 `sched-daemon-ecore`、#444 `icon-cache` 语义哈希、**#438 `IOServicePM` active/thunk 修复** |
| `UniXNU-sheng` 平台层 | `aaf0e3fe`（上游 `82b9ecf` 全量 80 提交 + 本机补丁） | 含 QcomCamera / Virtual UVC、QcomDwc3 USB-C/DP 修复、AKS keybag 支持、#279 `dpu-vblank`、#291 MDP MMIO 排空、#273 麦克风 2ms 默认、`#260` 蓝牙休眠电源、`#261` Wi-Fi 802.1X、`#262` `awdl_dp_mode` sysctl、`#294` WillSleep 充电温控、`#325` PCIe0 GCC sleep vote、`#323` 电池/快充/refkey、`#326` 显示旋转/加速度计/虚拟键盘 |
| `Adreno740` | `372f906` | `f24b2ab`（含 #41–#45）+ `#46`（coherent 显示唤醒延长等待）+ `#35`（dropViews 释放泄漏） |
| `GopFramebuffer` | `68d383b` | 上游 `main` `94af491`（含 #22–#30：CursorPlane、4 层前端、VBlank CoarseOvershoot 修复）+ `#21`（`disp-standby` 门控时钟保护 MDP MMIO） |
| `NativeMetal` | `635fdae` | 基于 v15 稳版 `6620131`（含 `#129` 双平面 YCbCr GPU CSC、并行编译等）+ `#122`（workgroup barrier 不退出，缓存 tag `v122-barrier1`）+ `#134`（FMA 走 VALU `ir3_nosalu`）+ `#136`（PM4 scratch 延迟分配） |
| `Ath12kWifi` | `b087314` | 含 `#24`（802.1X Enterprise + 外部 EAP/PMK）、`#25`（AWDL ROC pre-launch/跨 5GHz）、`#26`（STA ROC backoff）、`#27`（WCN7850 省电 group peer 恢复） |
| `QcomIris` | `3944d59` | 含 `#4`（AV1/UBWC stride/IOSurface 释放）和 `#5`（HEVC Main10/420f 编码） |
| `ShengUfs` | `a097c09` | `RootLayout.h` 目标分区绑定 **`"macos"`**（双系统专用 512GB 分区） |
| `AppleKeyStoreState` | `f08daaa` | 上游 DER SEQUENCE / keybag 修复序列 |
| `DarwinBoot` | `28bf7ae` | 32 MiB 内核物理加载对齐（16K L2 必需） |
| `uefi-sheng` (UEFI FD) | 16GB 补丁 + 16K DarwinBoot（`4,924,743` B） | 与 `v15` 相同的可用引导头（本机 16GB `window` 已验证） |

### 镜像内关键二进制 SHA-256（实机解包校验）

| 文件 | 大小 / 说明 | SHA-256（前 16 位或全量） |
| :--- | :--- | :--- |
| `kernel.macho` | 原生 16 KiB，完整 VROOTKEY + POST HMAC | `6bfe6f6807f86841dfb1e714bf00e73780a46c8f2d28e078ecd0b38e58edb44c` |
| `kernel.macho.crypto-hmac.json` | POST HMAC 记录 | `hmac_sha256 = 3a0a7af0835be69133faaa935ff141bab5f092b4920a448df70e0ab8d2726ef7`（`hmac_file_offset = 0x8e5615b`） |
| `kernel.macho.adt` | 6 条 `text-fixups`，16GB 窗口 | `475a59f61fb88ef1d6c0d2ba48b564c2d2cca2f39b4b460f380028d4f41c2373` |
| `kernel.macho.gpuaddon` | 含 v18 NativeMetal（417 项） | `0bc4c7b46a67a84ea76c437c1b02685ffec18a70f4842b1ee33dccb2586ef0aa` |
| `kernel.macho.trustcache` | 追加 v18 CDHash 后的 7 模块 | `9202e371e06b7479d50fa613553eddf528db1d429a7df419ee41c6fe2135b17b` |
| NativeMetal `CDHash` | 16 KiB 页签名 | `18c4cff16f8675e1837b52935b526391556975d9` |
| 最终双系统 `boot_a` 镜像 | `129,474,560` B | `321494492eb42cf6ebc3e1ffa55270dea1e3693e72cf55d5fb8d7dceb62bcfc2` |
| 最终单系统 `boot_b` 镜像 | `78,348,288` B | `3ff7ed6c72183a279db0a734f09c79a1b95c0468f98464c990716e34178571d1` |

> 本仓库不上传 `.img` 二进制（不建 Releases），请按 `docs/BUILD_GUIDE.md` 用 `scripts/build_v18_4_images.py` 本地一键生成。

---

## 2. `v18.4` 启动参数与关键配置

配置文件：`configs/unixnu-v18.4-16k.toml`（`args` 字符串长度 **926 字节**，小于 999 字节硬上限）。

与 `v15` 参数基底的差异（全部实测确认）：

| 参数 | 状态 | 作用 / 原因 |
| :--- | :--- | :--- |
| `thermal=1 thermal-level=1` | **开启（v18.4 新增）** | 开启 `ThermalLevel.cpp` 的 `AppleSMCSensorDispatcher` 服务（`mTPL` 键），让 macOS 原生 `thermalmonitord` 每秒拉取 SoC 热压力并发布 `com.apple.system.thermalpressurelevel`（`NSProcessInfo.thermalState` 和 `pmset -g therm` 可见）。 |
| `awdl=1` | 开启 | AirDrop / AWDL 接口启用；配合 Ath12kWifi `#24/#25/#26/#27` 全量补丁。本机 `awdl=1` 单独开可稳定进桌面；**但不要叠加 `wifi_aspm=1` 或 `als=2`**。 |
| `sched-daemon-ecore=1` | 开启 | `#442` 后台 daemon E 核放置策略，减少后台守护进程抢占 X3 大核发热。 |
| `vm_compression_limit=163840` | 开启 | 16K 页下压缩池上限 `163840 × 16 KiB = 2.5 GiB`（切勿抄 4K 的 `1048576`，否则 16 GiB 撑爆 `kernel_map`）。 |
| `cpufreq=4` / `gpu-dcvs=1` / `gpu-power=9` | 开启 | 动态 CPU 调频 + GPU DCVS + 完整 GMU 初始化。 |
| `vsync=120 vsync-fixed=1 dpu-scanout=2` | 开启 | 保持 120Hz 直接扫描输出。 |
| `dpu-ubwc=2` | **关闭（勿在命令行开启）** | 16GB 实机实测（v18.2）开启后出现 30 秒看门狗硬复位回 fastboot。 |
| `als=2` / `orient=1` | **关闭（勿在命令行开启）** | 传感器 FastRPC/Apps SMMU 冲突与加速度计栈风险。 |
| `aks-keybag=1` / `aks-refkey=1` | **关闭（命令行不开启）** | 切换钥匙串模型/身份会导致现有 Data 的 `apfs_keybag_init` 失败与 `AppleKeyStoreUserClient MACF` 拒绝。 |
| `disp-standby=3` | **关闭（命令行不开启）** | 当前 `awdl=1` 同开历史上出现过 23–33s 硬重启，不作为默认开启项。 |

### ADT `/chosen/text-fixups`（6 条，v18.4 配置）

由 `scripts/patch_chosen_text_fixups.py` 或 `scripts/build_v18_4_images.py` 自动写入（保留 `/chosen/darwinboot-memory-size = 0x340000000` 16GB 内存窗口）：

1. `dyld_shared_cache_arm64e.03,5de1134,08060037,1f2003d5`
2. `dyld_shared_cache_arm64e.03,6fcd28c,3f270071,3f230071`（v18 新增）
3. `dyld_shared_cache_arm64e.03,6fcd7b4,400900b4,4a000014`（v18 新增）
4. `dyld_shared_cache_arm64e.03,5dfde50,c332082a,e303162a`
5. `appstoreagent,6d3388,412a009021801f91,c12a009021803391`
6. `dyld_shared_cache_arm64e.11,7389ac4,cbce2794,7bd32294`

> 切勿注入 `SupportsSiriKey`（触发 `hiservices-xpcservice` 崩溃）。


### 运行时 LaunchDaemon 与实机设置差异说明

- 仓库中的 `configs/com.mi6spro.tune.plist` 仍保留早期示例（含 `kern.unixnu_charge_limit=80`），**作者实机当前已取消 80% 充电限制**（`kern.unixnu_charge_limit=0`），所以本镜像启动参数里不写 `charge_limit`，如果你安装过该 plist 请自行确认是否需要 80% 保护。
- 同理 `kern.unixnu_power_mode`：开机默认是 `0`（auto）。想要日常更凉可在「系统设置 → 电池」开启低电量模式或执行 `sudo pmset -b lowpowermode 1`（持久化由 macOS `pmset` 保存，不需要额外 LaunchDaemon）。

---

## 3. 历史踩坑更正（重要）

- **`v16` 全系列失败的真正原因不是补丁冲突**：经过对比 `v15` 构建历史记录，v15 打包时显式执行了 `patch_kernel_vroot_uuid.py` 替换 **完整 395 字节 `VROOTKEY`**，而后续 `v16`、`v16-r2`、`v16-r3`、`v16-fix` 全部遗漏了这一步（内嵌的是占位/默认 key），导致内核校验 UFS root policy 失败直接复位回 fastboot，没有 panic 日志。
- 一旦补上 395 字节 `VROOTKEY`，原本“被判死刑”的 `Adreno740#45`、`NativeMetal#122`、`UniXNU#438` 等都能正常编译和启动（v18.4 已在包含它们的状态下稳定运行）。
- 为避免再次漏步骤，本仓库新增 `scripts/build_v18_4_images.py`，将 **VROOTKEY → UUID → HMAC → ADT → gpuaddon → trustcache → 双镜像打包 → 校验** 串成一条不可跳步的流程。

## 4. 历史版本记录

- **`v16.1`**：过渡稳定版（仅 `UniXNU` 主体合并上游 39 个提交，`UniXNU-sheng`/Gop/Adreno/NativeMetal 保持 v15），已验证稳定。
- **`v15` / `v15-r2`**：首个稳定原生 16K 全驱动底座（`hw.memsize ≈ 15.03 GiB`、455 GiB 存储）。
- **`v14` / `v13-r6`**：早期 16K 基线（参数见 `docs/v14-16k-verification.md`）。
- **`v11-clean`**：4 KiB 页 + `dyld-align16k=1` 方案。
