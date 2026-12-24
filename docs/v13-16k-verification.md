# v13-r4 Native 16 KiB Build & Verification (Xiaomi Pad 6S Pro 16GB + 1TB)

> **历史记录**：当前实机版本已升级至 **`v14`**，见 [v14-16k-verification.md](v14-16k-verification.md)。本页 `v13-r4` 当时仍开启 `dpu-ubwc=2`、`disp-standby=3`、`platform-sleep=1`、`awdl=1`、`ufs_ah8=1`、`wifi_aspm=1`，后续排错发现这些参数会导致掉帧、UFS 假死或桌面冻死；最终稳定组合为 `v13-r6`（关闭上述项）并作为 `v14` 底座。

Date: 2026-12-20

## Summary
Upgraded from the 4 KiB + `dyld-align16k=1` `v11-clean` baseline to **native 16 KiB CPU pages** (`hw.pagesize=16384`, `vm.pagesize=16384`, `hw.memsize=16140664832`) on 16GB `sheng` dual-boot (`macos` GPT partition).

## Components
- **UniXNU**: `main` (`f6d2ecbb`) + `-fmacro-prefix-map` (`patches/xnu-build-macro-prefix-map.patch`) + `GopFramebuffer#20` (`cbc3217`, `bool sheng_display_standby_wait_awake()`).
- **UniXNU-sheng**: `main` (`b8c13963`, including `#221/#222/#224/#227/#228/#229/#230/#231/#232/#242/#243/#244/#245/#248/#249`) + `#247` (`dpWorker` `wait_awake` retry) + PMIC SDAM48 clean-restart fix (`UniXNU-sheng#200`) + `ShengFastRpc` C++23 & `__DATA_CONST` fixes (`patches/sheng-fastrpc-cpp23-and-prelink-const.patch`) + `ShengUfs` dual-boot `macos` partition (`patches/shengufs-dualboot-macos-partition.patch`).
- **NativeMetal**: `cb6ca42` (PR #78–#85: AIR-to-NIR v6, breezeczz v425-v469 opts, >255B HDR, Weather/VFX FP16, UBWC 4.0 + `0x1F` fix, 332 precompiled `.nmir3` desktop shaders, 16 KiB-signed).

## Key Root Causes Solved During Bring-Up
1. **16GB Native 16K `vm_kern.c:3241` (`kmem_data_private_range`) panic**:
   - Carrying over the 4 KiB `vm_compression_limit=1048576` allocated 16 GiB of compressor VA on 16 KiB pages, overflowing `kernel_map`. Setting `vm_compression_limit=163840` (2.5 GiB) resolves it cleanly.
2. **`#249` `ShengFastRpc.cpp` & `__PRELINK_TEXT` overflow**:
   - Fixed missing `<IOKit/IOMemoryDescriptor.h>` and C++23 `-Werror` issues (`volatile` casts/increments, `IOOptionBits` OR).
   - Moved `kShengSensorRegBlob[107300]` from `__TEXT,__const` to `__DATA_CONST,__const` (-107 KiB `__PRELINK_TEXT`).
3. **`NativeMetal#87` (`f00ab65`) desktop instability**:
   - Introduced `@try/@finally` incompatible with `-fno-objc-exceptions` and caused `WindowServer` 126% CPU / desktop freezes. Pinning `cb6ca42` (PR #85) reduced `WindowServer` to 0.2–4.5% CPU with 0 stalls.
4. **Boot-arg isolation (`als=2` and `aks-data-identity=2`)**:
   - `als=2` (`ShengFastRpc` Apps SMMU takeover) conflicted with `Ath12kWifi` at boot; disabling `als=2` restored instant Wi-Fi bring-up while keeping `dpu-ubwc=2` and `dp=3` active.
   - Omitting `aks-data-identity=2` preserved existing `/chosen/unique-chip-id` Keychain/iCloud compatibility.

## Hardware Telemetry (`v13-r4`)
- `hw.pagesize=16384`, `vm.pagesize=16384`, `hw.memsize=16140664832`
- `hw.unixnu_dpu_ubwc_scanout=2`
- `WindowServer`: 4.5% CPU, 1.4% RAM; `flips=2103 / latches=2103 / retires=2103`, `mapfail=0`, `err=0x0`, `gpu busy=2-9%`
- `disp standby`: `req=3 mode=3 st=3 rdy=1`, `sleep psci=0x40000004 err=0`
- `wifi aspm`: `rdy=1 sup=1 en=1`, `wifi sleep en=2`, `UFS ah8=1/1ms/0xc01 poison=0/0/0`
- `dmesg`: 0 kernel/driver errors; Bluetooth keyboard (`v24097 c0`) & iCloud verified working.
