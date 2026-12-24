# v14 Native 16 KiB Build & Verification (Xiaomi Pad 6S Pro 16GB + 1TB)

Date: 2026-12-20 / 2026-12-21

## Summary
`v14` builds on the rock-solid **`v13-r6`** native 16 KiB baseline and pulls in clean upstream improvements without the camera stack (`#255/#258`) or the unstable `NativeMetal#87/#88` change:

- **Kernel**: `UniXNU` (`f6d2ecbb` + `-fmacro-prefix-map`) + `UniXNU-sheng` `v14-16k` (`ec3a65f` + `#247` + `#200` + `ShengUfs` `v13-macos-part` + macOS Data UUID `C1A1BED5-0202-4E01-9131-99CA91627DA5`)
- **GPU**: `NativeMetal` `v14-16k` (`9a951be3`: `cb6ca42` + PR `#86` + PR `#83` cherry-picks, built with `--pagesize 16384`, 332 precompiled `.nmir3` shaders, CDHash `39d138f7544d1d7372e231b5196142f7979f5ad7`)
- **Display**: `GopFramebuffer#20` (`cbc3217`)
- **ADT**: 16GB `darwinboot-memory-size = 0x340000000` + 4/4 `/chosen/text-fixups`
- **Boot args**: `unixnu-v14-16k.toml` (same clean `r6` args: NO `platform-sleep`, `disp-standby`, `awdl`, `als`, `dpu-ubwc`, `dp`, `aks-data-identity`, `dyld-align16k`, `ca-free-wakeup`)

## Image Files & SHA256
- **Dual-boot `boot_a`**: `boot_a-dualboot-huanmeng-16g-455g-v14.img` (`128,356,352` bytes)
  - SHA256: `fd22e21623f552a2a778f20d5228d39569c574b7b63c792d6fc308b2789f3ea7`
  - Includes Android v4 header, `kShimC4` dual-boot menu (`Android` / `macOS`), `UNXNFAT1` ramdisk (`72,296,624` B), and 392-byte `KPMF` dual-boot menu trailer at `0x7a688b0` (`+0x108` = ramdisk length).
- **Single-system `boot_b`**: `sheng-huanmeng-16g-455g-v14.img` (`77,230,080` bytes)
  - SHA256: `ad6850710683e5a78dc5c253e0fa0aa0f2405fb7b6d253eb90734af94b38d6bf`
  - UEFI `v12-uefi-kernel-16k.bin` (`4,924,743` B) + matching `UNXNFAT1` ramdisk.
- **Kernel HMAC**: `kernel_sha256 = b94a8eb7602ec6b88bbb337c41a3e91abb80bb241c16c606b5ef7093836b4f8c`, `hmac_sha256 = 5086576f196216298b437983a9458d672e30f034acc4b6075fe2213a8bcf56de`
- **NativeMetal CDHash**: `39d138f7544d1d7372e231b5196142f7979f5ad7` (appended to `huanmeng-trustcache-v14.bin`)

## Key Fixes Since v13
1. **4/4 `/chosen/text-fixups` applied** (fixes `Apps.app` missing user apps and Safari):
   - `dyld_shared_cache_arm64e.03+0x5de1134` (BGRA scanout)
   - `dyld_shared_cache_arm64e.03+0x5dfde50` (AirPlay Metal GPU clone)
   - `appstoreagent+0x6d3388` (Mac App Store cross-container app recognition)
   - `dyld_shared_cache_arm64e.11+0x7389ac4` (`AppPredictionClient` `URLByResolvingSymlinksInPath` fixup from `UniXNU-sheng` commit `090aa71`)
2. **`UniXNU-sheng#250` (`82c7918`)** GPU DCVS restored to mainline `simple_ondemand` thresholds (`>=85%` jump to max, `80ms` step-down, `1.1x` smooth scaling) while keeping `display_wake` and thermal hysteresis — lowers GPU heat under video playback.
3. **`NativeMetal#83` + `#86`** defensive hardening on top of `cb6ca42`:
   - `#86`: copy `_uboSpec*` / `_binningVariant*` ivars in `nm_v2_clone_compiled_function`
   - `#83`: Tier-2 bindless heap eager binding / `gpuResourceID` fallback / preamble `load_global` guard; sub-16x16 LRZ skip; coherent/volatile atomics; commit-time argbuf/transient CPU sync.
4. **Stable `r6` boot parameters**: removed `platform-sleep=1`, `disp-standby=3`, `awdl=1` after real-hardware isolation proved these caused intermittent desktop freezes (while `ping` stayed alive and UFS/display counters were clean).
5. **`kern.unixnu_ufs_ah8=0`**: value is milliseconds (`0` = off); `1` caused 33k AH8 sleeps and 229 timeouts in 7 minutes.
6. **`kern.unixnu_wifi_aspm=0`**: avoids WCN7850 `en0` simultaneous `retransmission timeout drop` stalls (still keeps `kern.unixnu_wifi_sleep_off=2` for deep sleep power saving).

## Hardware Telemetry (`v14`)
- `hw.pagesize=16384`, `vm.pagesize=16384`, `hw.memsize=16140632064` (16 GB)
- `NativeMetal` CDHash `39d138f7544d1d7372e231b5196142f7979f5ad7`; `WindowServer` settled at `6.2%` CPU after initial shader cache warm-up
- `[direct scanout] flips=1547 mapfail=0 waits>=8ms=0`; `[swap stats] fence_waits=1 slow=0 longest=8022us max_depth=2`
- `[gpu dcvs] level=7 changes=259 failed=0 busy=9%`; `[gpu llcc] fail=0:0x0:0x0`
- `[ufs] max=3046us timeouts=10 poison=0/0/0 ah8=1/0ms/0x0`
- `kern.unixnu_wifi_diag: wifi: st=17 ep=110717cb mhi=21 nw_st=4 err=0`
- `text-fixup` logs: all 4 entries `applied` within 90s of boot (`00:04:10`–`00:05:38`)

## Known Remaining Issues
- **Electron/Chromium apps on Adreno 740**:
  - Douyin (`抖音.app`) video shows visual corruption + heavy GPU/CPU load (no kernel GPU faults).
  - Bilibili (`哔哩哔哩.app` 1.21.2) `Helper (GPU)` hangs in uninterruptible `U`/`UN` kernel state (cannot be killed even with `kill -9`).
  - Tracked upstream: https://github.com/UniXNU/NativeMetal/issues/90
- **Camera**: upstream merged SM8550 `QcomCamera` (`#255`) + Virtual UVC 1.1 (`#258`), intentionally **skipped** in `v14` pending `UniXNU#409` (`arm_vm_init` `__NATIVE_RODATA` mapping).
- **Reboot tip**: after `fastboot reboot`, unplug USB-C from host Mac while booting macOS to avoid `QcomDwc3Xdci` early-boot enumeration hang.
- **Camera/issue tracker**: https://github.com/UniXNU/UniXNU-sheng/issues/256, https://github.com/zus12873/unixnu-huanmeng/issues/2
