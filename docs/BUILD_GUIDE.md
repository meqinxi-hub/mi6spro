# 从零编译与打包指南（macOS 主机，原生 16 KiB）

> **首次从原厂单系统装机？** 如果你的平板尚未拆分 `userdata` / 还没有第一份可启动的 16K macOS 参考镜像（用来提供配对 `VROOTKEY` 与 APFS Data 卷 UUID），请先按 **[`docs/FIRST_TIME_INSTALL.md`](FIRST_TIME_INSTALL.md)** 完成首次分区、生成专属根镜像与初始化 Data 卷，再回到本文档做增量编译升级。

本文档说明如何在 Mac 上从源码编译并打包 **小米平板 6S Pro（`sheng`，16GB RAM + 1TB / 双系统 `macos`/`unixnu` 分区）** 的原生 **16 KiB 页** macOS 27.3 (`26C5035r`) 镜像（双系统 + 独立直启）。

---

## 一、宿主机依赖准备

- Xcode（完整版，本文使用 Xcode 26.x 路径 `/Applications/Xcode.app` 或 `~/Downloads/Xcode.app`，含 iPhoneOS 26.5 SDK 与 `codesign`）
  - `sudo xcode-select -s /Applications/Xcode.app/Contents/Developer` 或设置 `DEVELOPER_DIR`
- 构建工具：`cmake`、`ninja`、`meson`、`bison`、`mtools`（`mcopy` / `mdir`）、`dtc`、`llvm`（`llvm-objcopy` / `llvm-nm` / `llvm-size` / `llvm-readelf`）
- `glslangValidator`（用于 NativeMetal / Mesa Turnip）
- `TianoCompress`（EDK II BaseTools，编译 `uefi-sheng/Mu_Basecore` BaseTools 后位于 `BaseTools/Source/C/bin/TianoCompress`；用于 `UNXNFAT1` 分块压缩）
- `rustup`（`1.98.0` 含 `rust-src` / `llvm-tools` 与 `arm64e-apple-darwin` 目标）
- Python **3.12+**（`./unixnu` 依赖 `tomllib`；本仓库脚本也兼容 Python 3.12）
- Android platform-tools（`fastboot`）

---

## 二、准备源码并应用 `v18.4` 补丁

需要准备三个目录：`UniXNU`、`UniXNU-sheng`、`uefi-sheng`（它们之间存在相对路径依赖 `board.toml` 里的 `"unixnu" = "../UniXNU"`，建议放在同一个工作目录下）。

```bash
# 在工作目录下操作
WORKSPACE=$(pwd)
git clone https://github.com/UniXNU/UniXNU.git
git clone https://github.com/UniXNU/UniXNU-sheng.git
git clone https://github.com/UniXNU/uefi-sheng.git

cd UniXNU && git checkout --detach ef97191f && cd ..
cd UniXNU-sheng && git checkout --detach 82b9ecf && git submodule update --init --recursive && cd ..

# 初始化 UniXNU 的子模块，然后对齐到 v18.4 要求的子模块 commit
cd UniXNU && git submodule update --init --recursive && cd ..
```

### 应用 `v18.4` 全套源码补丁（推荐）

先克隆本仓库（`mi6spro`）：

```bash
git clone https://github.com/meqinxi-hub/mi6spro.git
MI6=$(pwd)/mi6spro
```

用一键补丁脚本应用 6 个组件的 patch 并 checkout 到精确子模块 commit：

```bash
# 先预检（--dry-run 不修改文件）
python3.12 "$MI6/scripts/apply_v18_4_sources.py" --workspace "$WORKSPACE" --dry-run

# 正式应用补丁和子模块 pin
python3.12 "$MI6/scripts/apply_v18_4_sources.py" --workspace "$WORKSPACE" --apply
```

> **必须核对的两项设备私有配置（换自己的平板必改！）**：
> 1. `UniXNU-sheng/configs/sheng_macos_defconfig` 中 `CONFIG_XNU_OWNER_DATA_VOLUME_UUID` 必须是你平板当前 Data 卷的真实 APFS UUID（可用 `diskutil info /System/Volumes/Data` 查看）。本仓库默认写的是作者本机 `C1A1BED5-0202-4E01-9131-99CA91627DA5`。
> 2. `UniXNU-sheng/drivers/ShengUfs/RootLayout.h` 中分区名应保持 `"macos"`（双系统专用分区），单分区方案不要照抄。

确保 `UniXNU/scripts/build-xnu-4k-baseline.sh` 的 `EXTRA_CFLAGS` 带有 `-fmacro-prefix-map`（v18 分支已内置该 commit；若从干净基线打 patch，`UniXNU-upstream-to-v18.4.patch` 已包含）。

---

## 三、编译原生 16 KiB 内核（含驱动 prelink）

```bash
export PATH="/Users/$USER/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$WORKSPACE/UniXNU"

XNU_ARM64_16K_PAGES=1 ./unixnu kernel   --device "$WORKSPACE/UniXNU-sheng"   --os macos-27.3-26C5035r   -j 8
```

编译产物：`UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos/kernel/kernel.macho`（约 147 MB 的 Kernel Collection）。

> **注意**：`kernel.macho` 此时的 VROOTKEY 还是上游默认占位 key，**不能直接刷入双系统盘**！

---

## 四、编译 16 KiB 页签名的 NativeMetal 驱动

NativeMetal 在 `v18` 中独立于内核编译（源码可放在 `UniXNU/drivers/NativeMetal` 或单独目录）：

```bash
export UNIXNU_CODESIGN_PAGESIZE=16384
python3.12 UniXNU/scripts/build-native-metal-plugin.py   --target macos27   --source "$WORKSPACE/UniXNU/drivers/NativeMetal"   --pagesize 16384   --out /path/to/v18-native-metal
```

- 需要 macOS 27.3 的预编译 `.nmir3` 着色器缓存时，可额外传入 `--air-cache-tar <预编译着色器缓存包.tar.gz>`（332 个 `.nmir3`），省去数分钟逐 shader 编译。
- 构建完成后记录 `CDHash`：
  ```bash
  codesign -dvvv /path/to/v18-native-metal 2>&1 | grep CDHash=
  ```
  （实机 `v18.4` 的 CDHash 为 `18c4cff16f8675e1837b52935b526391556975d9`。）

---

## 五、准备封装参考文件（来自你本机一份能正常启动的 16G 镜像）

`pack_boot_images.py` 是**增量重封装器**：它保留参考镜像里的 16GB UEFI 引导头、`kShimC4` 双系统菜单、ADT 16GB 窗口和 `kernel.macho.vroot` / `scratch-data.img`（455 GiB 种子），只替换内核、配置、ADT 的 fixups、GPU bundle 和 trustcache。

你至少需要一份**该平板原本就能启动的 16G 参考镜像（以及同一代的 `boot_a`）**，先解包拿到这些参考件（以 `v15` 为例）：
- `v15-fat.img`：参考镜像 FAT32 ESP 原始镜像（256 MiB）
- `sheng-huanmeng-16g-455g-v15.img` / `boot_a-dualboot-huanmeng-16g-455g-v15.img`：参考 `boot_b` / `boot_a`
- `huanmeng-kernel-v15.macho`：**`--vroot-from` 的来源**（包含你机器 UFS root policy 匹配的 395 字节 `VROOTKEY`）
- `v13-r2-fixed.adt` 或 `v15` 镜像里的 `kernel.macho.adt`（含 `darwinboot-memory-size=0x340000000`）
- 参考 `gpuaddon`（含 `ShengAudio.driver` 等）和参考 `trustcache`

> **为什么 `--vroot-from` 绝对不能省？**
> 历史 `v16` 全系列黑屏回 fastboot 就是因为漏拷了 395 字节 `VROOTKEY`，导致新内核用默认 key 去验 UFS 上的已签名 root policy 失败，直接硬件复位（无 panic 日志）。

---

## 六、一键封口 + 打包（推荐）

本仓库提供的 `scripts/build_v18_4_images.py` 把「VROOTKEY 替换 → Data UUID 校验 → arm64e HMAC 封口 → ADT 6 条 fixups → gpuaddon/trustcache 重打 → UNXNFAT1 / KShimC4 / KPMF 打包 → 校验」串成单条命令，杜绝漏步：

```bash
python3.12 "$MI6/scripts/build_v18_4_images.py"   --unixnu "$WORKSPACE/UniXNU"   --uefi "$WORKSPACE/uefi-sheng/Mu_Basecore"   --base-fat /path/to/v15-fat.img   --kernel "$WORKSPACE/UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos/kernel/kernel.macho"   --vroot-from /path/to/huanmeng-kernel-v15.macho   --data-uuid C1A1BED5-0202-4E01-9131-99CA91627DA5   --adt-in /path/to/reference/kernel.macho.adt   --gpuaddon /path/to/reference/huanmeng-gpuaddon.bin   --trustcache /path/to/reference/huanmeng-trustcache.bin   --metal-bundle /path/to/v18-native-metal   --metal-cdhash 18c4cff16f8675e1837b52935b526391556975d9   --toml "$MI6/configs/unixnu-v18.4-16k.toml"   --boot-ref /path/to/sheng-huanmeng-16g-455g-v15.img   --dualboot-ref /path/to/boot_a-dualboot-huanmeng-16g-455g-v15.img   --out-dir ./dist/v18.4
```

产出：
- `./dist/v18.4/boot_a-dualboot-huanmeng-16g-455g-v18.4.img`（含 `kShimC4` + 392B `KPMF` 双系统启动器）
- `./dist/v18.4/sheng-huanmeng-16g-455g-v18.4.img`（独立直启 macOS）

脚本会强制断言：
1. 395 字节 `VROOTKEY` 与 `--vroot-from` 完全一致；
2. `kernel_sha256`、内嵌 `hmac_sha256` 与 `crypto-hmac.json` 三者一致（`UNIXNU_XNU_ARCH=arm64e` 在 prelink **之后**重封）；
3. `boot_a` 与 `boot_b` 的 `UNXNFAT1` 长度和 `KPMF+0x108` 严格相等。

刷入与回退见 `docs/FLASH_AND_RECOVERY.md`。
