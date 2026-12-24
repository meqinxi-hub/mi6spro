# 从零编译与打包指南（macOS 主机，v14 原生 16 KiB）

本文档说明如何在 Apple Silicon Mac 上从源码编译 **小米平板 6S Pro（`sheng`，16GB RAM + 1TB / 455 GiB macOS 分区）** 的原生 **16 KiB 页** macOS 27.3 (`26C5035r`) 内核与驱动，并打包双系统镜像（`boot_a` + `boot_b`）。

---

## 一、宿主机依赖准备

- Xcode Command Line Tools（`clang`、`codesign`、`xcrun`、`codesign`）
- `cmake`、`ninja`、`meson`、`bison`、`mtools`（`mcopy` / `mdir`）、`dtc`
- `glslangValidator`（用于 NativeMetal / Mesa Turnip）
- `TianoCompress`（EDK II BaseTools，位于 `uefi-sheng/Mu_Basecore/BaseTools/Source/C/bin/TianoCompress`，用于 `UNXNFAT1` 分块压缩）
- `rustup`（`1.98.0` 含 `rust-src` / `llvm-tools` 与 `arm64e-apple-darwin` 目标）
- Python 3.12+（`tomllib` 等，用于 `./unixnu`）与普通 `python3`（可用于本仓库独立脚本）
- `android-platform-tools`（`fastboot`）

---

## 二、拉取源码并切换到 `v14` 基线

```bash
git clone https://github.com/zus12873/unixnu-huanmeng.git
cd unixnu-huanmeng
git submodule update --init --recursive
```

关键组件基线（2026-12-20/21）：
- `UniXNU`: `f6d2ecbb` + `patches/UniXNU/0002-xnu-fmacro-prefix-map.patch`（或确保 `build-xnu-4k-baseline.sh` 传入 `-fmacro-prefix-map`）
- `UniXNU-sheng`: `ec3a65f`（已含 `#250` GPU DCVS、`#251`–`#253` 官方修复）再应用 `patches/v14/UniXNU-sheng-v14-16k.patch`（含 `#247` dpWorker、`#200` PMIC 重启修复、`ShengUfs` `macos` 分区、本机 Data UUID `C1A1BED5-0202-4E01-9131-99CA91627DA5`）
  - 如自行构建，请将 `configs/sheng_macos_defconfig` 中 `CONFIG_XNU_OWNER_DATA_VOLUME_UUID` 改为目标机器实际 Data 卷 UUID。
- `GopFramebuffer`: `53f49cd` + `patches/v14/GopFramebuffer-pr20-wait-awake-bool.patch`（即 `cbc3217`）
- `NativeMetal`: `cb6ca42` + `patches/v14/NativeMetal-v14-pr83-pr86-on-cb6ca42.patch`（PR `#86` + `#83`，`9a951be3`；**跳过 `#87/#88`**）

---

## 三、编译内核（原生 16 KiB + 16GB）

```bash
cd UniXNU
python3.12 ./unixnu kernel \
  -D ../UniXNU-sheng \
  --os macos-27.3-26C5035r \
  --local . \
  -j 12
```

输出：`UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos/kernel/kernel.macho`

### 封口三连（必须按顺序）

```bash
# 1) 修补 395 字节 VROOTKEY 与 APFS Data UUID（使用该机此前能正常启动的 kernel / VROOT 参考）
python3 scripts/patch_kernel_vroot_uuid.py \
  --kernel out/sheng/macos-27.3-26C5035r/sheng_macos/kernel/kernel.macho \
  --vroot-from <reference-kernel.macho> \
  --old-data-uuid 79157BD4-6A8C-45D6-A0EB-11FEA89BDE46 \
  --new-data-uuid C1A1BED5-0202-4E01-9131-99CA91627DA5 \
  --output huanmeng-kernel-v14.macho

# 2) 封核心加密 POST HMAC（必须指定 UNIXNU_XNU_ARCH=arm64e）
UNIXNU_XNU_ARCH=arm64e python3 UniXNU/scripts/seal-source-crypto-kernel.py huanmeng-kernel-v14.macho
# 自动生成 huanmeng-kernel-v14.macho.crypto-hmac.json
```

---

## 四、编译 16 KiB `NativeAdrenoMetal.bundle`（NativeMetal）

```bash
python3 UniXNU/scripts/build-native-metal-plugin.py \
  --target macos27 \
  --pagesize 16384 \
  --source UniXNU/drivers/NativeMetal \
  --out v14-native-metal
```

- 输出目录包含 `Contents/MacOS/NativeAdrenoMetal` 与 332 个预编译 `.nmir3` 着色器缓存。
- 记录签名 CDHash（`codesign -dvvv v14-native-metal/Contents/MacOS/NativeAdrenoMetal` 的 `CDHash=`，v14 为 `39d138f7544d1d7372e231b5196142f7979f5ad7`）。
- 用 `scripts/repack_gpuaddon_audio.py` 替换 `gpuaddon` 中的 `GPUBundles/NativeAdrenoMetal.bundle/`（保留 `ShengAudio.driver` 及其他组件）：
  ```bash
  python3 scripts/repack_gpuaddon_audio.py kernel.macho.gpuaddon huanmeng-gpuaddon-v14.bin \
    --metal-bundle v14-native-metal
  ```
- 用 `scripts/patch_trustcache.py` 或 `UniXNU/scripts/trust-append-module.py` 将新 CDHash 写入 `trustcache`：
  ```bash
  python3 scripts/patch_trustcache.py kernel.macho.trustcache huanmeng-trustcache-v14.bin \
    --cdhash 39d138f7544d1d7372e231b5196142f7979f5ad7
  ```

---

## 五、修补 ADT（16GB 窗口 + 4 条 `text-fixups`）

保留 16GB `darwinboot-memory-size = 0x340000000` 与 `/defaults/insecure_hpr=1`，并写入 4 条 `text-fixups`（含 `AppPredictionClient` 修复 `Apps.app`）：

```bash
# 方式 A：只改 /chosen/text-fixups（无损、逐属性校验；推荐）
python3 scripts/patch_chosen_text_fixups.py kernel.macho.adt kernel-v14.adt

# 方式 B：全量 ADT 修补（同时注入 insecure_hpr 与芯片名）
python3 scripts/patch_adt.py kernel.macho.adt kernel-v14.adt \
  --soc-name "Qualcomm Snapdragon 8 Gen 2" \
  --apply-text-fixups
```

> ⚠️ 切勿向 ADT 写入 `SupportsSiriKey`（会触发 `hiservices-xpcservice` 崩溃限流）。
> 如用于另一台机器，请确认其 ADT 的 16GB 内存窗口（`darwinboot-memory-size`）与 UEFI 16GB 补丁一致。

---

## 六、打包 16K `boot_b` 与双系统 `boot_a`（含 `KPMF` 尾表）

使用本仓库脚本一步完成 FAT 更新、`UNXNFAT1` 编码、`boot_b` 与双系统 `boot_a` 打包，并防止漏掉 392 字节 `KPMF` 双系统菜单表：

```bash
python3 scripts/pack_boot_images.py \
  --unixnu /path/to/UniXNU \
  --uefi /path/to/uefi-sheng/Mu_Basecore \
  --base-fat v13-r2-fat.img \
  --toml configs/unixnu-v14-16k.toml \
  --adt kernel-v14.adt \
  --kernel huanmeng-kernel-v14.macho \
  --hmac-json huanmeng-kernel-v14.macho.crypto-hmac.json \
  --gpuaddon huanmeng-gpuaddon-v14.bin \
  --trustcache huanmeng-trustcache-v14.bin \
  --boot-ref sheng-huanmeng-16g-455g-v13-r2.img \
  --dualboot-ref boot_a-dualboot-huanmeng-16g-455g-v13-r2.img \
  --out-boot-b sheng-huanmeng-16g-455g-v14.img \
  --out-boot-a boot_a-dualboot-huanmeng-16g-455g-v14.img
```

打包完成后**必须**运行校验脚本：

```bash
python3 scripts/verify_boot_images.py \
  --boot-a boot_a-dualboot-huanmeng-16g-455g-v14.img \
  --boot-b sheng-huanmeng-16g-455g-v14.img
```

校验内容：Android v0/v4 头、`kShimC4` 标记、`UNXNFAT1` 载荷、`KPMF` 尾表（`+0x108` 等于 ramdisk 长度）与头字段（`0x8` / `0x1010` / `0x1020`）一致。

---

## 七、运行时 LaunchDaemon 配置

将以下配置安装到平板 `/Library/LaunchDaemons/`：
- `configs/com.mi6spro.maxvnodes.plist`：`kern.maxvnodes=98304`
- `configs/com.mi6spro.tune.plist`：
  - `kern.unixnu_charge_limit=80`
  - `kern.unixnu_ufs_ah8=0`（毫秒，`0`=关；`1` 会引发 UFS 超时假死）
  - `kern.unixnu_wifi_aspm=0`（避免 `awdl`/WCN7850 断流）
  - `kern.unixnu_wifi_sleep_off=2`
  - `kern.unixnu_panel_bias_sleep=1`
