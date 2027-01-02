# 刷入、测试与升级恢复指南（`v21` · HyperOS 4 `OS4.0.4.0`）

---

## 一、正式刷入与分区说明

> **HyperOS 4 (`OS4.0.4.0.XNXCNXM`) 槽位提示**：OTA 升完澎湃 OS 4 后设备默认处于 **`_b` 槽**。请先确认当前活跃槽位，**将双系统镜像刷到当前活跃槽（示例为 `boot_b`），直进 macOS 兜底镜像刷到非活跃槽（示例为 `boot_a`）**。

- **`boot_b`（活跃槽）**：包含黄金树中文 `kShimC4` 图形双系统启动器（`macOS` 默认 10 秒 + `Android OS4.0.4.0` + `重启` + `关机`）与 **v21 静音加速白苹果 UEFI**（0s BDS 提速 + 居中纯白苹果 Logo）。
- **`boot_a`（备槽兜底）**：独立静音白苹果直启 macOS `v21` 镜像（不经过 `kShimC4` 外层菜单）。
- 刷写这两个分区**不会改动** 512 GB 的 `macos` 分区、Android `userdata` 或 `gpt` 分区表。

### 1. 校验与刷写命令

```bash
# 进入 fastboot（Android 下：adb reboot bootloader，或长按音量下 + 电源键）
fastboot devices

# 正式刷入（注意：若当前已在 b 槽，不要重复执行 fastboot set_active b！）
fastboot flash boot_b boot_b-dualboot-OS4.0.4.0-v21.img
fastboot flash boot_a sheng-huanmeng-16g-455g-v21.img
fastboot reboot
```

> **防重启/关机掉 Fastboot 双重说明**：
> 1. `v21` 内核已在 `BootReset.c` 永久修复 PMIC `SDAM48` `mode-bootloader` 残留问题（Data 挂载后自动清零，重启/关机再次幂等清零），正常使用下**重启与关机再开机均会直接回到黄金树双系统菜单**。
> 2. 刷机时仍请**不要对当前已活跃的 `b` 槽重复执行 `fastboot set_active b`**（它会把高通 A/B 槽位的 `slot-successful:b` 重置为 `no`）；如不慎执行过，在双系统菜单进一次澎湃 OS 4 桌面即可永久恢复 `slot-successful:b = yes`。

### 2. `v21` 实机镜像哈希（本地自打包复核）

| 文件 | 大小（字节） | SHA-256 |
| :--- | :--- | :--- |
| `boot_b-dualboot-OS4.0.4.0-v21.img` | `131,899,392` | `966ca383605ef502af93cbc6d38806944fa18861c44611afe47babdf15ab4fbe` |
| `sheng-huanmeng-16g-455g-v21.img` | `78,675,968` | `b67eeae6aa0d16bf7b2e6db129f89f3f79b9f33713f00233366ddcaff8d5d64d` |

> 注意：因为 FAT 卷序列号与文件写入时间戳随打包时间变化，本地重打的 `.img` 整包 SHA-256 与上表会略有不同（内部 `kernel.macho` / `unixnu.toml` 等载荷会一致）。
> 本仓库 Git 分支与 Releases 均不上传含设备专属 `VROOTKEY`/UUID 及系统固件的 `.img` 二进制，请按 `docs/BUILD_GUIDE.md` 本地构建。

---

## 二、出问题时的回退方法

任何时候遇到「进度条后重启回 fastboot」或「进桌面卡死」，**不要慌，系统盘和 Data 分区都还在**，只需回退引导：

1. 平板关机后进 fastboot（按住音量减 + 电源键）。
2. 刷回任意一份你验证过稳定的旧版双系统 + 直启镜像（例如 `v18.3` 或 `v16.1`）：
   ```bash
   fastboot flash boot_a boot_a-dualboot-旧稳定版.img
   fastboot flash boot_b sheng-huanmeng-旧稳定版.img
   fastboot set_active a
   fastboot reboot
   ```

> **菜单里不要误点 `Initialize macOS Data and boot`**：正常进系统永远选 `Boot`（或等自动倒计时），第二项是格式化重建 Data 用的。

---

## 三、如何读取上次静默重启前的内核日志（无 panic 文件时）

遇到「进桌面 30 秒左右直接回 fastboot、/Library/Logs/DiagnosticReports 为空」时，内核的内置 UFS 日志环其实还在（`BootLog.c`）：

1. 用任一能进系统的镜像启动进 macOS（例如回滚到稳定版后进桌面）。
2. SSH 登录平板，执行：
   ```bash
   sudo sh -c 'sysctl -b kern.unixnu_prev_log > /tmp/prev.bin && chmod 644 /tmp/prev.bin'
   ```
3. 把 `/tmp/prev.bin` 拷回 Mac（`scp`），在 Mac 上用 `UniXNU-sheng/scripts/read-sheng-log.py` 解码：
   ```bash
   python3.12 UniXNU-sheng/scripts/read-sheng-log.py --prev prev.bin --out ./prev-logs
   ```
4. 查看输出目录里的 `msgbuf.txt`（内核环形消息）与 `latest.txt`（最后一次日志轮次），本次正是靠它定位到桌面阶段传感器/钥匙串/显示参数组合触发看门狗复位。

---

## 四、刷机后自检清单

- [ ] 双系统图形菜单正常显示 `Android` 与 `macOS`
- [ ] 进 macOS 后 `sysctl hw.memsize` 约为 `16139501568`（~15.03 GiB），`hw.pagesize = 16384`
- [ ] `ioreg` /「关于本机」识别 `Adreno 740`、`Metal 3`
- [ ] `pmset -g therm` 有正常输出（`v18.4` 开启了 `thermal-level=1`）
- [ ] Wi-Fi 正常、触控正常、蓝牙键盘正常、外放声音正常
- [ ] 在 macOS 点「重新启动」后回到双系统菜单或正常进系统（`88d599f` 已合入）
- [ ] 插电高负载发热时可在「系统设置 → 电池」开启低电量模式（`sudo pmset -b lowpowermode 1` 让用电池时自动低功耗）

---

## 五、澎湃 OS OTA 升级后的恢复

1. 使用系统内 OTA 更新或卡刷完整包，**切勿使用 `flash_all`**（全清脚本会破坏分区表并抹掉 `macos` 分区）。
2. OTA 后安卓 `boot` 会刷入新槽位并切默认槽位，双系统菜单暂时消失，但 `macos` 分区和数据仍完整保留。
3. 从新澎湃 OS 卡刷包中提取新版原厂 `boot.img`，用 `kShimC4sheng-3OS` 与现有的独立 `sheng-huanmeng-16g-455g-v18.4.img` 重新合成新的 `boot_a` 并刷入即可恢复双系统。
