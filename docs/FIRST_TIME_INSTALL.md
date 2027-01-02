# 从零首装底座指南（原厂单系统 16GB + 1TB → 双系统 `v21`）

本文面向**当前仍是原厂单系统澎湃 OS、尚未拆分 `userdata` 分区、手头还没有第一份可启动 macOS 参考镜像**的小米平板 6S Pro（`sheng`，16GB + 1TB，已解锁 BL）用户，梳理最稳妥的「从 0 到 1」完整顺序。

> 如果你已经有一份可启动的 16K macOS 底座镜像，可直接跳至 [`docs/BUILD_GUIDE.md`](BUILD_GUIDE.md) 进行增量编译与升级。

---

## 一、澎湃系统版本顺序建议

**强烈建议：先在原厂单系统状态下升级到目标澎湃版本（推荐 `OS4.0.4.0.XNXCNXM`），再拆分区建双系统。**

原因有三点：
1. **避免被 OTA 冲掉引导**：从 `OS3` 升到 `OS4` 会更新 Android `boot`（内核升至 `5.15.197`）、切槽（通常 `_a` → `_b`）并同步刷新底层 `abl`/ADSP 充电固件；先一步升到位并确认正常进桌面，后续只需按当前活跃槽打一次双系统包。
2. **120W 快充三固件表原生匹配**：`UniXNU-sheng #385`（本仓库 `v20` / `v21` 已合入）验证过的三套 `battmgr` 属性表为 `OS1.0.1.0` / `OS4.0.4.0` / `OS4.0.24`，升级到 `OS4.0.4.0` 可直接自动识别并满血快充。
3. **一次性落盘 `slot-successful` 标记**：单系统升完进一次澎湃桌面后，当前活跃槽（例如 `_b`）的 `slot-successful:b` 已为 `yes`；之后刷入双系统时只要**不重复执行 `fastboot set_active b`**，就不会触发 A/B 槽位重试计数耗尽。

> **注意**：升级请用系统 OTA 或卡刷完整包，**切勿使用线刷 `flash_all`**。升完后先确认 `fastboot getvar current-slot`，并从同版本官方完整卡刷包中提取一份干净的 `boot.img` 留存备用。

---

## 二、划分 1TB 双系统 GPT 分区（LUN 0）

参考上游官方分区指引 [`dual-system-partition`](https://unixnu.com/porting/dual-system-partition)，在 TWRP 中使用 `parted` 调整 `/dev/block/sda`（LUN 0）：

1. 先备份原分区表并记录原 `userdata` 的分区号、起始与结束位置。
2. 删除原 `userdata` 后，在同一空间内顺次重建两个相邻分区：
   - `userdata`：分配给澎湃 OS（例如 1TB 机型留 ~430–480 GB）；
   - **`unixnu` 或 `macos`**：分配给 macOS（例如 512 GB）。
3. **关于分区命名（`unixnu` vs `macos`）**：
   - 上游 `UniXNU-sheng`（合入 `ShengUfs #33` 后）默认查找顺序为 **`unixnu` → `userdata`**；
   - 本仓库 `v21`（`patches/v21/0006-shengufs-main-to-v21-macos-primary.patch`）查找顺序为 **`macos` → `unixnu` → `userdata`**。
   - **推荐**：首次从零直接用上游首装包打底座、随后升级本仓 `v21` 时，将分区命名为 **`unixnu`** 即可同时兼容上游原版与本仓 `v21`（无需二次改名）；如果命名为 `macos`，首次编首装底座前需给 `ShengUfs/RootLayout.h` 打上 `"macos"` 补丁。
4. 仅在 TWRP 中格式化新 `userdata`，重启进入澎湃 OS 4 确认安卓系统正常可用。

---

## 三、用上游 `UniXNU-sheng` 生成专属首装底座（解决 VROOTKEY 与 Data UUID）

首次从零安装**不需要借用他人镜像**——上游 [`UniXNU-sheng`](https://github.com/UniXNU/UniXNU-sheng#setup-ci-build-and-flashing) 会为你的机器生成一整套互相配对的 `VROOTKEY`、`userdata-root.img` 与初始 APFS Data 种子：

1. **下载官方 macOS 27.3 IPSW**：`UniversalMac_27.3_26C5035r_Restore.ipsw`（下载地址见 `UniXNU/profiles/os/macos-27.3-26C5035r/profile.toml`）。
2. **生成只读根系统镜像 `userdata-root.img`**：
   ```bash
   cd UniXNU
   ./unixnu build userdata -D ../UniXNU-sheng --os macos-27 --ipsw /path/to/UniversalMac_27.3_26C5035r_Restore.ipsw --dry-run
   ./unixnu build userdata -D ../UniXNU-sheng --os macos-27 --ipsw /path/to/UniversalMac_27.3_26C5035r_Restore.ipsw
   ```
3. **生成首装引导镜像 `boot-16gb.img`**（推荐 Fork `UniXNU-sheng` 跑 GitHub Actions `package` workflow，或在 Mac 本地构建）：
   - 关键选项：`os=macos`、`page_size=16k`、`ram=16gb`、`init_data=true`；
   - `data_size_gib` 按你的 macOS 分区大小设定（例如 512 GB 分区设为 `455` GiB，为前面的只读根镜像与末尾 1 GiB 日志区留出余量）。
   - 该次构建会自动生成**配对的 395 字节 `VROOTKEY`（`kernel.macho` 与 `kernel.macho.vroot` 签名一致）**与 `scratch-data.img` 种子。
4. **刷入只读根系统镜像到 macOS 独立分区（切勿刷到 `userdata`！）**：
   ```bash
   # 根据你在第二步起的分区名，二选一（绝对不要写成 userdata！）
   fastboot flash unixnu out/sheng/macos-27.3-26C5035r/sheng_macos/userdata/userdata-root.img
   # 或：
   # fastboot flash macos out/sheng/macos-27.3-26C5035r/sheng_macos/userdata/userdata-root.img
   fastboot reboot bootloader
   ```
5. **临时引导并首次初始化 Data 卷**：
   ```bash
   fastboot boot boot-16gb.img
   ```
   在引导菜单中选择 **`Initialize macOS Data and boot`**（仅首次安装执行一次，将 `scratch-data.img` 写入持久化 Data 卷）。
6. **记录专属 UUID 并备份首装参考底座**：
   成功进入 macOS 桌面后，在终端执行：
   ```bash
   diskutil info /System/Volumes/Data | grep "Volume UUID"
   ```
   妥善保管这串 **APFS Data Volume UUID** 与本次成功的 `boot-16gb.img`（解包即可得到后续增量编译升级所需的 `--vroot-from`、`--base-fat` 与 `--adt-in`）。

---

## 四、升级到本仓 `v21` 并合成 `kShimC4` 双系统

拿到阶段三的可启动底座后，即可按 [`docs/BUILD_GUIDE.md`](BUILD_GUIDE.md)、[`patches/v21/README.md`](../patches/v21/README.md) 与 [`docs/PITFALLS_CHECKLIST.md`](PITFALLS_CHECKLIST.md) 完成最终升级：

1. 将 `UniXNU-sheng/configs/sheng_macos_defconfig` 中的 `CONFIG_XNU_OWNER_DATA_VOLUME_UUID` 改为你自己的 Data 卷 UUID。
2. 按 `patches/v21/` 应用全部补丁（含 `BootReset.c` 永久清零 `SDAM48` 防重启/关机掉 Fastboot、`DarwinBoot` 居中纯白苹果 Logo、三梯队稳定驱动），编译 16K 内核、16K `NativeAdrenoMetal.bundle` 并执行 `scripts/patch_uefi_silent.py`（5 处静音 + `BdsWait` 3s→0s 提速）。
3. 确认 16GB 内存补丁（`scripts/patch_uefi_16gb.py`，`0x2650 == 0x1400000F`）与 395 字节 `VROOTKEY` / `arm64e` POST HMAC 全部校验通过。
4. 使用 `kShimC4sheng-3OS` + 本仓 [`dualboot/kshimc/`](../dualboot/kshimc/README.md) + 阶段一提取的 `OS4.0.4.0` 原厂 `boot.img` 合成双系统镜像，刷入活跃槽 `boot_b`（直启兜底版刷 `boot_a`，切勿重复执行 `fastboot set_active b`）。
