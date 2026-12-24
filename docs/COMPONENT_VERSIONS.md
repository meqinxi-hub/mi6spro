# 当前实机在用安装包（v14 原生 16 KiB）组件清单与补丁应用顺序

> 历史版本（v11 4K、v13-r4/r6 16K）保留在文末参考；当前主线为 **`v14`**（原生 16 KiB 页，16GB `sheng`，macOS 27.3 `26C5035r`）。

## 1. `v14` 核心底座与源码提交

| 仓库 / 组件 | `v14` 提交 / 版本 | 补丁 / 说明 |
| :--- | :--- | :--- |
| `UniXNU` | `f6d2ecbb` | `-fmacro-prefix-map`（`patches/UniXNU/0002-xnu-fmacro-prefix-map.patch`）防止 `__PRELINK_TEXT` 溢出；`GopFramebuffer` 固定 `cbc3217`（PR `#20`） |
| `GopFramebuffer` | `cbc3217` (PR `#20`) | `bool sheng_display_standby_wait_awake()` 修复 + 跳过休眠态 DPU MMIO；见 `patches/v14/GopFramebuffer-pr20-wait-awake-bool.patch` |
| `UniXNU-sheng` | `ec3a65f` + `#247` + `#200` + `ShengUfs` `v13-macos-part` | 含 `#250` GPU DCVS 主线阈值、`#251`–`#253` 官方 C++23 / `__PRELINK_TEXT` 修复、`#247` dpWorker 重试、`#200` PMIC SDAM48 正常重启清零、`ShengUfs/RootLayout.h` 绑定 `macos` 分区、`CONFIG_XNU_OWNER_DATA_VOLUME_UUID="C1A1BED5-0202-4E01-9131-99CA91627DA5"`；完整 diff 见 `patches/v14/UniXNU-sheng-v14-16k.patch` |
| `NativeMetal` | `cb6ca42` + PR `#86` + PR `#83` (`9a951be3`) | 跳过 `#87/#88`；`--pagesize 16384` 签名，332 条预编译 `.nmir3` 桌面着色器缓存，CDHash `39d138f7544d1d7372e231b5196142f7979f5ad7`；diff 见 `patches/v14/NativeMetal-v14-pr83-pr86-on-cb6ca42.patch` |
| `ShengAudio.driver` | 随 `gpuaddon` 打包 | `audio=4`，`ShengAudio.driver` 编入 `Library/Audio/Plug-Ins/HAL/` |
| UEFI / Boot | `v12-uefi-kernel-16k.bin` (`4,924,743` B) | 16GB 内存补丁 + 16K 页支持；保留 `kShimC4` 双系统菜单与 392 字节 `KPMF` 尾表 |

## 2. `v14` 关键配置与修复

- **启动参数**：`configs/unixnu-v14-16k.toml`（沿用 `r6` 稳定参数）：
  - 保留：`vm_compression_limit=163840`（16K × 163840 = 2.5 GiB，防止 16GB 机型 `vm_kern.c:3241` panic）、`aks-sls=3`、`dpu-scanout=2`、`cpufreq=4`、`gpu-dcvs=1`、`gpu-power=9`、`audio=4`、`wifi=5`、`bluetooth=1`、`ca-triple-buffer=1`、`uefi-watchdog=1`。
  - 关闭 / 不启用：`platform-sleep=1`、`disp-standby=3`、`awdl=1`、`als=2`、`dpu-ubwc=2`、`dp=3`、`aks-data-identity=2`、`dyld-align16k=1`、`ca-free-wakeup=1`。
- **ADT (`kernel.macho.adt`)**：
  - 保留 16GB 窗口 `darwinboot-memory-size = 0x340000000`（`3` 个窗口）。
  - 通过 `scripts/patch_chosen_text_fixups.py` 或 `scripts/patch_adt.py --apply-text-fixups` 写入 4 条 `/chosen/text-fixups`：
    1. `dyld_shared_cache_arm64e.03,5de1134,08060037,1f2003d5`（8-bit BGRA 扫描）
    2. `dyld_shared_cache_arm64e.03,5dfde50,c332082a,e303162a`（AirPlay Metal GPU 克隆）
    3. `appstoreagent,6d3388,412a009021801f91,c12a009021803391`（Mac App Store 跨容器识别）
    4. `dyld_shared_cache_arm64e.11,7389ac4,cbce2794,7bd32294`（`AppPredictionClient` 修复 `Apps.app` 列表）
  - **不要**注入 `SupportsSiriKey`（避免 `hiservices-xpcservice` 崩溃限流）。
- **运行时 LaunchDaemon**：
  - `configs/com.mi6spro.maxvnodes.plist`：`kern.maxvnodes=98304`（16GB 放宽 vnode 上限）。
  - `configs/com.mi6spro.tune.plist`：
    - `kern.unixnu_charge_limit=80`
    - `kern.unixnu_ufs_ah8=0`（**注意单位是毫秒**，`1` 表示 1ms 自动休眠，会导致 UFS 33k 次休眠 / 229 次超时 / 619ms 延迟与假死；设为 `0` 关闭）
    - `kern.unixnu_wifi_aspm=0`（避免 WCN7850 `en0` 全连接 `retransmission timeout drop`）
    - `kern.unixnu_wifi_sleep_off=2`（待机断电保留）
    - `kern.unixnu_panel_bias_sleep=1`

## 3. 关键打包流程（避免开不了机 / 丢双系统菜单）

1. 编译内核（`unixnu kernel -D ../UniXNU-sheng --os macos-27.3-26C5035r --local .`）后，应用 `scripts/patch_kernel_vroot_uuid.py`（替换完整 **395 字节** `VROOTKEY` 与 Data UUID），再以 `UNIXNU_XNU_ARCH=arm64e` 运行 `UniXNU/scripts/seal-source-crypto-kernel.py` 生成 `.crypto-hmac.json`。
2. 编译 `NativeMetal`：`UniXNU/scripts/build-native-metal-plugin.py --target macos27 --pagesize 16384 --source <NativeMetal> --out <dir>`，记录输出 `CDHash`，通过 `scripts/repack_gpuaddon_audio.py`（或 NGPUADD2 合并）写入 `gpuaddon`，并用 `scripts/patch_trustcache.py` / `trust-append-module.py` 追加到 `trustcache`。
3. 修补 ADT：`scripts/patch_chosen_text_fixups.py`（保留 16GB 窗口，仅更新 `/chosen/text-fixups`）。
4. 用 `scripts/pack_boot_images.py` 更新 FAT、编码 `UNXNFAT1`、生成单系统 `boot_b` 与双系统 `boot_a`（**必须保留 392 字节 `KPMF` 尾表，且更新 `KPMF+0x108` 为 ramdisk 长度**）。
5. 用 `scripts/verify_boot_images.py` 校验镜像头、`kShimC4`、`KPMF`、`UNXNFAT1` 大小一致后再 `fastboot boot` / `fastboot flash`。

## 4. 已验证避坑项

- `als=2`：`ShengFastRpc` 重编程共享 Apps SMMU，导致 `Ath12kWifi` 启动失败。
- `dpu-ubwc=2`：120Hz 下 `fence_waits` 飙至 88.3%（`7176/8123`），`waits>=8ms` 占 58.4%，明显掉帧。
- `platform-sleep=1` / `disp-standby=3` / `awdl=1`：在 16K `v13` 上导致运行 3–15 分钟后屏幕冻死、SSH 卡死（`ping` 4.8ms 仍回包），关闭后（`v13-r6`）稳定运行一整晚。
- `aks-data-identity=2`：生成新 `/private/var/.unixnu-aks-identity-v1`，导致原 iCloud Keychain 与蓝牙 LTK 失效。
- `NativeMetal#87` (`f00ab65`)：导致 `WindowServer` 126% CPU 与桌面卡死（`#88` 仅修编译）；固定用 `cb6ca42` + `#83` + `#86`。
- `gpu-ifpc=1` / `kern.unixnu_sleep_psci=1`：易触发 GPU 或集群挂起/看门狗复位进 fastboot。
- 刷机重启后**先拔掉 USB-C 数据线**再进 macOS，避免 `QcomDwc3Xdci` 枚举冲突。
- 同步 `VROOTKEY` 必须替换完整 **395 字节**（不要只改前 40 字节）。

## 5. 历史版本记录（v11 / v13）

- **`v11-clean`（4 KiB + `dyld-align16k=1`）**：早期稳定版，使用 `NativeMetal` `9ab2d5a` + 308/332 `.nmir3` 缓存；本仓库 `configs/unixnu.toml` 为 v11 配置保留。
- **`v13-r4` / `v13-r6`（原生 16 KiB）**：`v13-r4` 记录见 `docs/v13-16k-verification.md`（当时仍开启 `dpu-ubwc=2`、`disp-standby=3`、`platform-sleep=1`、`awdl=1`、`ufs_ah8=1`、`wifi_aspm=1`，后续排错发现不稳定）；`v13-r6` 关闭上述风险项后稳定一整晚，成为 `v14` 的参数底座。
