# 当前实机在用安装包（v11-clean）组件清单与补丁应用顺序

基线：`zus12873/unixnu-huanmeng` 的 `huanmeng/main`（2026-12-12 同步），在其上叠加以下补丁。
补丁均以 `git apply` 方式应用到对应仓库/子模块的**基线提交**之上。

## 1. 内核与驱动（按仓库）

| 仓库 / 子模块 | 基线提交 | 补丁（本仓库 `patches/`） | 作用 |
| :--- | :--- | :--- | :--- |
| `UniXNU` | `huanmeng/main` `77b6ba9` | `UniXNU/0001`–`0004` | 16GB bootstrap 表、`-fmacro-prefix-map`、ARMv8 加密 ISAR0 探测、上游 PR #366（去 DEVELOPMENT 跟踪/UBSan） |
| `UniXNU` | 同上 | `UniXNU/0005`、`0006`、`0007` | 上游 PR #372（`NOTE_WL` bit9 workloop 探测）、PR #373（`FD_CLOFORK`/`F_DUPFD_CLOFORK`/`fchflagsat`/`fsctlat`）、`build-native-metal-plugin.py` 补 `-Wno-missing-field-initializers`（适配 Xcode 26.5 编译 `NativeMetal` `9ab2d5a`） |
| `UniXNU-sheng` | `huanmeng/main` `25d8b33` | `UniXNU-sheng/0001` | 正常重启清 PMIC bootloader 标志（重启回双系统菜单） |
| `UniXNU-sheng` | 同上 | `UniXNU-sheng/0002` | 上游 PR #183 移植：熄屏 Standby、面板偏压冷断电、硬件 DPU VBlank、PSCI 深睡、Wave B1 亮屏节能、WCN7850 ASPM L1、MHI M3、10 个运行时 `sysctl`、触摸唤醒钩子 `sheng_touch_post_display_wake`（**保持上游 R12 温控；不要带入 `gpu-bundle-system=1`**，否则 `/Library/GPUBundles` 被盖空、WindowServer 无 Metal 设备） |
| `UniXNU-sheng` | 同上 | `UniXNU-sheng/0003` | `board.toml` 中 `fingerprint=false`（本机无指纹运行时） |
| `UniXNU-sheng` | 同上 | `UniXNU-sheng/0004` | 上游 PR #154（短按电源键直接触发 macOS 休眠）、PR #189（蓝牙 2.4GHz Wi-Fi/AWDL 共存与平台睡眠恢复）、PR #190（USB Type-C 正反插、DP Alt-Mode 与睡眠静默） |
| `QcomDwc3` | 升级至 `aba651f` | — | 上游 `UniXNU/QcomDwc3#2`，配合 PR #190 的 USB 睡眠静默与唤醒恢复 |
| `ShengUfs` | `da1a072` | `ShengUfs/0001`、`0002` | 挂载 `macos` 分区；上游 PR #18（Auto-Hibern8、4 槽位流水读）+ RPMB 传输钩子 |
| `Ath12kWifi` | `9f32a5e` | `Ath12kWifi/0001` | 上游 PR #20：排队式 MHI M3（注意必须基于 `9f32a5e`，直接用 PR 分支会缺 `nw_wifi_country_get`） |
| `ArmCpu` | `d5d84eb` | `ArmCpu/0001` | 上游 PR #10 + #11：熄屏调试器会合预唤醒、PSCI `CPU_SUSPEND` 深睡 |
| `GopFramebuffer` | `530edd8` | `GopFramebuffer/0001` | 上游 PR #16：硬件 DPU VBlank IRQ、`retireSwap` 失败路径修复 |
| `RamBlock` | `00a6e5d` | `RamBlock/0001` | 上游 PR #7：4 MiB / 1024 段传输上限、多暂存区流水读 |
| `QcaBluetooth` | 固定到 `745fa87` | — | 与 PR #183 的 `qbt_set_wifi_coex` 符号配套 |
| `ShengHidInput` / `ShengNovatekTouch` | 保持 `06d783c` / `c5987b8` | — | 勿升级，否则缺 `native_hid_pen_*` 等符号、触摸笔链接失败 |
| `kShimC4sheng-3OS` | — | `kShimC4sheng-3OS/0001` | 双系统菜单第二项显示 `macOS` |

> 链接期坑：把 PR #183 直接 merge 到 `huanmeng/main` 会冲突几十个文件，改为逐文件取 PR 版本 + 保留本地 `BootReset.c`/`TouchProbe.cpp`/`BootWatchdogPolicy.c` 的方式（即 `UniXNU-sheng/0002`）。

## 2. 图形驱动 NativeAdrenoMetal

- 源码：`UniXNU/NativeMetal` `main` `9ab2d5a`（2026-12-16 合并的 **PR #74** A740/A750 并发 Binning/无锁提交/PRI 48R/延迟 MTLHeap UBWC4 修复 + **PR #75** 120Hz `WindowServer` RT 提交卸载/`TILE6_3` 小堆 RT/堆分配快路径），叠加本地补丁 `patches/NativeMetal/0001-foxlinne-coreimage-metallib-heap-and-mesa-compat.patch`（移植 Core Image `MTLFunctionStitchingGraph` 反射与 `bindings` 修复、无 `file://` 路径加载 `.metallib` 修复、间接纹理堆首次初始化修复，以及固定版 Mesa `85fda3b3` 编译兼容）。
- 构建：`UniXNU/scripts/build-native-metal-plugin.py --source <NativeMetal> --os-root <含桌面框架 *.metallib 的目录>`，离线预编译 **332** 条 `.nmir3` 桌面着色器缓存（`air_cache_entries=332`，缓存版本 v115）。
- 打入 `gpuaddon` 后需清理旧版 `NativeAdrenoMetal` CDHash 并把新 bundle 的 CDHash 写入 `trustcache`（`scripts/patch_trustcache.py`）。

## 3. 用户态（gpuaddon）新增组件（来自 v9）

`Xiaomi Pen.app` + `unixnu-focus-pen`、`sheng-power-bridge`、`sheng-session-restorer`、`unixnu-corefp-helper`、
`libunixnu_airdrop_compat.dylib` / `libunixnu_ids_compat.dylib` / `libunixnu_music_bridge.dylib`、
`com.apple.airplay.plist` / `com.apple.coremedia.plist`（AirPlay 走软编码）、`ShengAudio.driver`。
打包时用 `scripts/merge_gpuaddon_extras.py` 剔除旧 m2v `ShaderCache` 的 plist，并合并 trustcache。

## 4. 启动配置与设备树

- `configs/unixnu.toml`：含 `dyld-align16k=1`、`enable-jobs=com.openssh.sshd`、`acm_fastsim=1`、`awdl=1`、`platform-sleep=1`、`vsync-fixed=1`、`audio=4`；**不含** `debug=0x14e`。
- ADT：`scripts/patch_adt.py` 只注入 `insecure_hpr=1` 与芯片名；**不要**写入 `SupportsSiriKey`（会让 `hiservices-xpcservice` 连崩限流）。
- 运行时：
  - `configs/com.mi6spro.maxvnodes.plist`（`kern.maxvnodes=98304`）；
  - `configs/com.mi6spro.tune.plist`（开机一次性开启 `kern.unixnu_charge_limit=80`、`kern.unixnu_ufs_ah8=1`、`kern.unixnu_wifi_aspm=1`、`kern.unixnu_wifi_sleep_off=2`、`kern.unixnu_panel_bias_sleep=1`）。
- **已验证避坑项（请勿开启）**：
  - `gpu-ifpc=1`（boot-arg）：与新版 `NativeMetal`（PR #74/#75）在桌面首次合成时易触发 GPU 挂起卡死；
  - `kern.unixnu_sleep_psci=1`（sysctl）：SM8550 集群 PSCI 挂起易触发看门狗超时复位进 fastboot；
  - 同步 `VROOTKEY` 时必须替换完整 **395 字节** `_verified_root_key` 公钥块（不要只替换前 40 字节，否则触发 `SourceStorage.cpp:311` 验签失败）。

## 5. 打包流程要点（避免整包开不了机）

1. 内核：`patch_kernel_vroot_uuid.py`（带上设备现有 `VROOTKEY` 与 Data 卷 UUID）→ `seal-source-crypto-kernel.py`（`UNIXNU_XNU_ARCH=arm64e`）。
2. 复制上一版已验证的 FAT 镜像，仅替换变化的文件（`kernel.macho`、`.crypto-hmac.json`、`gpuaddon`、`trustcache`、`adt`、`unixnu.toml`）。
3. `ramdisk.encode` → 重写 boot 头 → `make_boot.py` 合成双系统镜像。
4. 先刷 `boot_a`（双系统）与 `boot_b`（单系统备用），保留上一版与原厂 `boot_a` 备份以便回滚。
