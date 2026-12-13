# 从零编译与打包指南（macOS 主机）

本文档说明如何在 Apple Silicon Mac 上从源码编译 `zus12873/unixnu-huanmeng`（macOS 27.3 `26C5035r`），并结合本仓库的补丁与脚本，打包出适用于 **小米平板 6S Pro（`sheng`，16GB RAM + 1TB / 512GB macOS 分区）** 的双系统引导镜像。

---

## 一、宿主机依赖准备

在 macOS 上需要准备以下工具链：
- Xcode Command Line Tools（`clang`、`codesign`、`xcrun`）
- `cmake`、`ninja`、`meson`、`bison`、`mtools`（`mcopy` / `mdir`）、`dtc`（Device Tree Compiler）
- `glslangValidator`（用于 NativeMetal / Mesa Turnip 着色器）
- `TianoCompress`（EDK II BaseTools，用于 `UNXNFAT1` 分块压缩）
- `rustup`（`1.98.0` 含 `rust-src` / `llvm-tools` 与 `aarch64-apple-darwin`）
- Python 3.12+（`pyyaml`、`mako`）
- `android-platform-tools`（`fastboot`）

---

## 二、拉取源码并应用补丁

```bash
git clone https://github.com/zus12873/unixnu-huanmeng.git
cd unixnu-huanmeng
git submodule update --init --recursive
```

### 应用本仓库补丁

1. **16GB 内存页表容量 + 修复 `__PRELINK_TEXT` 段溢出**（应用到 `UniXNU/`）：
   ```bash
   git -C UniXNU apply /path/to/mi6spro/patches/UniXNU/0001-xnu-16gb-bootstrap-capacity.patch
   git -C UniXNU apply /path/to/mi6spro/patches/UniXNU/0002-xnu-fmacro-prefix-map.patch
   ```
2. **正常重启/关机自动清除 fastboot 标志，回到双系统菜单**（应用到 `UniXNU-sheng/`）：
   ```bash
   git -C UniXNU-sheng apply /path/to/mi6spro/patches/UniXNU-sheng/0001-bootreset-clear-bootloader-on-clean-restart.patch
   ```
3. **双系统 `macos` 分区识别**（应用到 `UniXNU-sheng/drivers/ShengUfs/`）：
   ```bash
   git -C UniXNU-sheng/drivers/ShengUfs apply /path/to/mi6spro/patches/ShengUfs/0001-rootlayout-use-macos-partition.patch
   ```
4. **双系统菜单显示 `macOS` 而非 `Linux`**（应用到 `kShimC4sheng-3OS/`）：
   ```bash
   git -C kShimC4sheng-3OS apply /path/to/mi6spro/patches/kShimC4sheng-3OS/0001-make-boot-label-macos.patch
   ```

---

## 三、编译核心组件

### 1. 编译 macOS 27.3 内核
```bash
cd UniXNU
python3 unixnu defconfig sheng_macos_defconfig
python3 unixnu fetch
python3 unixnu tree --os macos-27.3-26C5035r
python3 unixnu kernel --os macos-27.3-26C5035r
```
输出位于 `UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos/kernel/kernel.macho`。

### 2. 编译新版 `ShengAudio.driver`（HAL 音频插件）
```bash
python3 UniXNU-sheng/scripts/build-sheng-audio-hal.py ./out/sheng-audio arm64e-apple-macos27.0
```
记下输出的 40 位 `CDHash`（位于 `out/sheng-audio/trust.json`），后续要写入 `kernel.macho.trustcache`。

### 3. 编译 `NativeAdrenoMetal.bundle`（NativeMetal）
按照 `UniXNU` 的 `build-boot-runtime.py` 或 `NativeMetal` 工程编译 `arm64e-apple-macos27.0` 目标的 `NativeAdrenoMetal.bundle`，使用 `--pagesize 4096` 进行 ad-hoc 签名并记录其 `CDHash`。

---

## 四、使用本仓库脚本打包完整载荷

1. **修补内核 `VROOTKEY` 与 APFS Data 卷 UUID**（避免 `offline scratch Data mount failed: 2`）：
   ```bash
   python3 scripts/patch_kernel_vroot_uuid.py \
     --kernel kernel.macho \
     --vroot-from reference-release-kernel.macho \
     --old-data-uuid 79157BD4-6A8C-45D6-A0EB-11FEA89BDE46 \
     --new-data-uuid <你的目标APFS-Data-UUID> \
     --output kernel-patched.macho

   UNIXNU_XNU_ARCH=arm64e python3 UniXNU/scripts/seal-source-crypto-kernel.py kernel-patched.macho
   ```

2. **修补 `sheng-uefi` 以兼容 kShimC 下的 16GB 内存**：
   ```bash
   python3 scripts/patch_uefi_16gb.py sheng-uefi.bin sheng-uefi-16g.bin
   ```

3. **修补设备树（修复登录黑屏 12 分钟卡顿 + 芯片名称显示）**：
   ```bash
   python3 scripts/patch_adt.py kernel.macho.adt kernel-patched.macho.adt \
     --soc-name "Qualcomm Snapdragon 8 Gen 2"
   ```

4. **更新 `gpuaddon` 与 `trustcache`**：
   ```bash
   python3 scripts/repack_gpuaddon_audio.py kernel.macho.gpuaddon gpuaddon-new.bin \
     --metal-bundle NativeAdrenoMetal.bundle \
     --audio-driver ShengAudio.driver

   python3 scripts/patch_trustcache.py kernel.macho.trustcache trustcache-new.bin \
     --cdhash <NativeMetal_CDHash> \
     --cdhash <ShengAudio_CDHash>
   ```

5. **写入 ESP FAT 镜像并压缩为 `UNXNFAT1`**：
   使用 `mcopy` 将上述文件与 `configs/unixnu.toml` 写入 FAT 镜像的 `::/EFI/UniXNU/` 和 `::/EFI/UniXNU/Payloads/`，再通过 `UniXNU/scripts/unixnu/ramdisk.py` 编码为 `UNXNFAT1`，打包为单系统 `boot.img`，最后用 `kShimC4sheng-3OS/packer/make_boot.py` 与原厂安卓 `boot_a` 合成双系统镜像。
