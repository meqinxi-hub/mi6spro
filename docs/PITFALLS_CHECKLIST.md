# Xiaomi Pad 6S Pro (`sheng`) 黑苹果编译与刷机铁律检查清单

每次出新版本（编译内核 / 改 `unixnu.toml` / 改双系统 `kShimC4` / 刷机）前，**必须逐条核对以下 10 条实机踩坑铁律**，避免重复返工：

1. **完整 395 字节 `VROOTKEY` + APFS Data UUID + `UNIXNU_XNU_ARCH=arm64e` POST HMAC**
   - 漏换任意一项都会导致进度条出不来或读几秒无报错直接退回 Fastboot。
   - 必须通过脚本强校验 395B `_verified_root_key`、Data UUID（`C1A1BED5-0202-4E01-9131-99CA91627DA5`）与 HMAC 偏移。
2. **`unixnu.toml` 的 `args` 长度严格 < 999 字节**
   - 超长会被 XNU 截断或直接触发早期启动异常。
3. **休眠与电源键息屏黄金组合：`platform-sleep=1 platform-sleep-psci=0 disp-standby=0`**
   - `platform-sleep=0` 会导致 ADT 的 `/defaults/sleep-disabled` 无法解除，**短按电源键无法息屏**。
   - 不写 `platform-sleep-psci=0` 会默认启用 PSCI 深睡导致待机唤醒死机/掉 Fastboot。
   - `disp-standby=3` 易触发亮屏黑死，保持 `disp-standby=0`。
4. **原生 16 KiB 页必配参数**
   - `vm_compression_limit=163840`（切勿沿用 4K 的 `1048576`）。
   - `ShengUfs/RootLayout.h` 目标分区名必须固定为 `"macos"`（不能改回 `"userdata"`）。
   - `sheng-uefi` 必须保留 `0x2650` 处的 16GB 内存补丁（`0x1400000F`）。
5. **静音无缝启动 UEFI 必过 `scripts/patch_uefi_silent.py` + 递归 `VolInfo` 校验**
   - 5 处静音补丁缺一不可：Sec `ClearFrameBuffer` NOP、46 处 `FrameBufferSerialPortLib` 静音、`UniXNUMenuSelect` 直接返回默认项、禁用 `[Si]` `BootLogo.bmp`、`GraphicsConsoleDxe` `OutputString`/`ClearScreen` 返回 `EFI_SUCCESS`。
6. **macOS 下 `clang + ld.lld` 编译 4 MiB `kShimC.bin` 的 3 条死规矩**
   - 链接时**必须去掉 `-static` 并显式传 `-Wl,-shared -Wl,-z,notext`**，校验 `.relas` 含 ~1,519 条 8 字节对齐 `R_AARCH64_RELATIVE`（0 条必进 Fastboot）、`.gots` 为 0 字节。
   - 归档必须用 `llvm-ar --format=gnu`（禁止 macOS BSD `ar`/`ranlib`）。
   - 开启 `CONFIG_KSHIM_MENU_CHINESE=y` 并关闭 `CONFIG_KSHIM_BOOT_LAST`，`llvm-objcopy -O binary` 截取前 `0x400000` 并校验前 64 字节引导头与 `prebuilt/sheng-runtime.bin` 一致。
7. **HyperOS 4 (`OS4.0.4.0.XNXCNXM`) 槽位与 120W 快充**
   - 升完 HyperOS 4 后活跃槽位在 **`_b`**，双系统刷 `boot_b`（必须封装对应 `OS4.0.4.0` 原厂内核 `5.15.197`），备槽 `boot_a` 刷直进 macOS 兜底。
   - 内核必须保留 `UniXNU-sheng #385` 三固件 `battmgr` 自适应 + `ShengChargeAuth.host_role_sent` 字段。
8. **防 macOS 重启掉 Fastboot（`slot-successful:b` 陷阱）**
   - 若当前已在 `b` 槽，**刷机时不要重复执行 `fastboot set_active b`**（它会把 `slot-successful:b` 重置为 `no`）。
   - 一旦重置，只需在双系统菜单进一次澎湃 OS 4 桌面即可永久写回 `slot-successful:b = yes`。
9. **macOS 纯净桌面启动（防重启后旧软件弹窗）**
   - 停用 `/Library/LaunchAgents/org.unixnu.sheng-session-restorer.plist` 并运行 `scripts/enable_clean_boot.sh` 锁定空 `com.apple.loginwindow.<UUID>.plist`。
10. **已证实冲突的运行期参数（禁止默认开启）**
    - `kern.unixnu_ufs_ah8=0`（设 `1` 是 1ms 休眠风暴）、`kern.unixnu_wifi_aspm=0`（防 AWDL 断流）、`dpu-ubwc=2`、`als=2`、`gpu-ifpc=1`、ADT 根节点禁止注入 `SupportsSiriKey`。
