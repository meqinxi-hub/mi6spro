# Xiaomi Pad 6S Pro (`sheng`) 16GB RAM + 1TB 双系统黑苹果全套方案

本仓库记录并开源了 **小米平板 6S Pro（代号 `sheng`，骁龙 8 Gen 2 / Adreno 740，16GB 内存 + 1TB 存储）** 运行 **Android + macOS 27.3 (`26C5035r`) 双系统** 的完整调优方案、内核/驱动补丁、打包脚本与踩坑排查经验。

上游核心底座基于 [`zus12873/unixnu-huanmeng`](https://github.com/zus12873/unixnu-huanmeng)（幻梦整合分支，基于 `UniXNU` 主线）以及 [`KuriyamaMirai08/kShimC4sheng-3OS`](https://github.com/KuriyamaMirai08/kShimC4sheng-3OS) 双系统引导框架。

---

## 实机达成效果

| 项目 | 实机状态 |
| :--- | :--- |
| **双系统菜单** | `kShimC` 图形菜单：第一项 `Android`，第二项 `macOS` |
| **运行内存** | **`15.03 GB`** 可用（彻底解决 16GB 机型在双系统下回退 6.46GB 问题） |
| **磁盘空间** | **`455 GiB`** APFS Data 卷（适配 1TB 机型拆分 512GB 给 macOS） |
| **图形加速** | 原生 **`NativeMetal`（`NativeAdrenoMetalV2` `9ab2d5a` + 3 组通用 Metal 修复）**，含 PR #74 并发 Binning/无锁提交 + PR #75 120Hz `WindowServer` 卸载 + **332** 条预编译 `.nmir3` 着色器缓存，`direct scanout` 0 等待延迟（`waits>=8ms = 0`） |
| **存储与内核** | 原生 UFS 顺序写入 **747.5 MB/s**；合入上游 PR #366 去除内核开发态跟踪与 UBSan 开销；ARMv8 硬件加密 **7/7** 全开 |
| **音频驱动** | 编译新版 **`ShengAudio.driver`** + `audio=4`，扬声器正常、`coreaudiod` 0% 占用 |
| **硬件识别** | 芯片显示 **`Qualcomm Snapdragon 8 Gen 2`** + 合规 10 位 Mac 序列号 |
| **网络与无线** | Wi-Fi（WCN7850）正常、开启 **`awdl0`**（AirDrop 接口）、蓝牙正常 |
| **开机与重启** | 秒进桌面（解决 12 分钟黑屏卡顿）、1 秒自动引导、无刷屏日志、正常重启回双系统菜单 |
| **电源管理** | 短按电源键真休眠（PR #154）、蓝牙/USB 睡眠静默（PR #189/#190），搭配 `com.mi6spro.tune.plist` 开启熄屏面板断偏置电、Wi-Fi ASPM L1/MHI M3 与 UFS AH8 节能 |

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

### 5. 在 macOS 里点「重新启动」总是直接掉进 Fastboot
- **原因**：`uefi-watchdog=1` 开机时为了防止死机变砖，会提前向高通 PMIC 的 `SDAM48` 寄存器写入 `bootloader` 重启标志。正常重启时如果不清零该标志，主板就会直接进 Fastboot。
- **解法**：应用 [0001-bootreset-clear-bootloader-on-clean-restart.patch](patches/UniXNU-sheng/0001-bootreset-clear-bootloader-on-clean-restart.patch)，在 `kPERestartCPU` / `kPEHaltCPU` 正常重启/关机时无锁清除该标志——**正常重启回双系统菜单，真正死机触发看门狗才进 Fastboot**。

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
- **原因**：新版 V8 `ThreadIsolation` 硬断言动态库基址 16 KiB 对齐；骁龙 8 Gen 2 MMU 只支持 4 KiB/64 KiB 粒度，无法切换为真 16 KiB 页。
- **解法**：内核已自带 `macos-dyld-16k-image-alignment.patch`（拦截 dyld 的 `mach_vm_allocate` trap，把镜像基址按 16 KiB 对齐，不改 `getpagesize()`），只需在 [configs/unixnu.toml](configs/unixnu.toml) 的启动参数加入 `dyld-align16k=1`。实测网易云 3.1.15 可正常运行。仍有仅检查 `getpagesize()==16384` 的软件不受益。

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
  2. 安装 [com.mi6spro.tune.plist](configs/com.mi6spro.tune.plist) 到 `/Library/LaunchDaemons/`，开机自动启用 `kern.unixnu_panel_bias_sleep=1`（熄屏断面板偏置电）、`kern.unixnu_wifi_sleep_off=2`（Wi-Fi MHI M3）、`kern.unixnu_wifi_aspm=1`（PCIe ASPM L1）与 `kern.unixnu_ufs_ah8=1`（UFS 自动休眠）；
  3. **避坑**：切勿开启 `kern.unixnu_sleep_psci=1`（易触发 SM8550 集群挂起看门狗复位进 fastboot）或 `gpu-ifpc=1`（易在桌面首次合成时挂死 GPU）；同步 `VROOTKEY` 时务必复制完整 **395 字节** `_verified_root_key` 公钥块。

---

## 仓库目录结构

```text
mi6spro/
├── README.md                                  # 本说明文档
├── configs/
│   ├── unixnu.toml                            # 静默快启配置文件（timeout=1, 无刷屏, audio=4, dyld-align16k=1, sshd）
│   ├── com.mi6spro.maxvnodes.plist            # 开机把 kern.maxvnodes 提到 98304
│   └── com.mi6spro.tune.plist                 # 开机开启待机省电参数与 80% 充电保护
├── docs/
│   ├── COMPONENT_VERSIONS.md                  # 当前实机安装包的组件版本与补丁应用顺序
│   ├── BUILD_GUIDE.md                         # 从零编译与打包指南
│   └── FLASH_AND_RECOVERY.md                  # 刷机测试、OTA 升级恢复与回退指南
├── patches/
│   ├── ShengUfs/                              # 0001 macos 分区、0002 PR #18（AH8+流水读+RPMB）
│   ├── UniXNU/                                # 0001–0006（含上游 PR #366/#372/#373）
│   ├── Ath12kWifi/ ArmCpu/ GopFramebuffer/ RamBlock/   # 上游 PR #20 / #10+#11 / #16 / #7 的移植补丁
│   ├── UniXNU-sheng/                          # 0001 重启修复、0002 PR #183 移植、0003 board.toml
│   └── kShimC4sheng-3OS/
│       └── 0001-make-boot-label-macos.patch
└── scripts/
    ├── patch_adt.py                           # 注入 insecure_hpr=1 与芯片名称
    ├── patch_kernel_vroot_uuid.py             # 修补 VROOTKEY 与 APFS Data UUID
    ├── patch_trustcache.py                    # 向 trustcache 写入新驱动 CDHash
    ├── merge_gpuaddon_extras.py               # 裁剪 gpuaddon 旧条目 + 合并 trustcache
    ├── patch_uefi_16gb.py                     # 修复 kShimC 下 16GB 内存检测
    └── repack_gpuaddon_audio.py               # 替换 NGPUADD2 中的 Metal/Audio 驱动
```

---

## 已知硬件限制（上游现状）

- **前后摄像头**：高通 SM8550 MIPI CSI/ISP 驱动尚未适配，目前内置摄像头不可用（可外接免驱 UVC USB-C 摄像头或使用手机虚拟摄像头）。
- **陀螺仪自动旋转**：macOS 本身无平板自动旋屏框架且未桥接陀螺仪，建议固定横屏使用。
- **架构提醒**：本机运行原生 **ARM64 (`arm64e`)** 版 macOS，安装软件请直接下载 **Apple Silicon / M 系列 / Universal** 版本。

---

## 致谢

- [`UniXNU`](https://github.com/UniXNU) & [`zus12873/unixnu-huanmeng`](https://github.com/zus12873/unixnu-huanmeng)（原生 Metal、音频、无线及电源管理支持）
- [`KuriyamaMirai08/kShimC4sheng-3OS`](https://github.com/KuriyamaMirai08/kShimC4sheng-3OS)（`sheng` 图形化多系统引导框架）
