# 刷入、测试与升级恢复指南

> **铁律：任何新打包的镜像，务必先用 `fastboot boot`（内存临时启动）验证无误，再使用 `fastboot flash` 正式写入分区！**

---

## 一、内存临时启动测试（安全无风险）

将平板重启至 Fastboot 模式后执行：

```bash
fastboot reboot-bootloader
sleep 8
fastboot boot boot_a-dualboot-huanmeng-16g-455g-v14.img
```

验证清单：
- [ ] 双系统菜单正常显示 `Android` 与 `macOS`
- [ ] 选择 `macOS` 后约 1 秒自动进入桌面（无 12 分钟黑屏等待）
- [ ] 「关于本机」内存显示 ~`15.03 GB`、芯片显示 `Qualcomm Snapdragon 8 Gen 2`
- [ ] 磁盘容量与预设一致（512GB 分区约 `455 GiB`）
- [ ] 扬声器有声音、Wi-Fi 正常、蓝牙/键盘正常、iCloud 正常
- [ ]（v14）`Apps.app` 列表完整显示第三方 App 与 Safari（4/4 `text-fixups` 生效）
- [ ] 在 macOS 中点击「重新启动」能回到双系统菜单，而不是直接掉进 Fastboot
- [ ] 建议刷完重启后**先拔掉连接电脑的 USB-C 线**再进 macOS，避免 `QcomDwc3Xdci` 开机枚举卡死

---

## 二、正式刷入分区

确认临时启动完全正常后，再刷入 `boot_a`（默认双系统槽位）和 `boot_b`（单系统备用槽位）：

```bash
# 检查当前槽位（一般为 a）
fastboot getvar current-slot

# 刷入双系统引导到 boot_a，单系统备用引导到 boot_b（v14）
fastboot flash boot_a boot_a-dualboot-huanmeng-16g-455g-v14.img
fastboot flash boot_b sheng-huanmeng-16g-455g-v14.img
fastboot reboot
```

### 当前版本镜像校验（v14，2026-12-21）
- `boot_a-dualboot-huanmeng-16g-455g-v14.img`（`128,356,352` B）
  - SHA256：`fd22e21623f552a2a778f20d5228d39569c574b7b63c792d6fc308b2789f3ea7`
- `sheng-huanmeng-16g-455g-v14.img`（`77,230,080` B）
  - SHA256：`ad6850710683e5a78dc5c253e0fa0aa0f2405fb7b6d253eb90734af94b38d6bf`
- 刷前可用 `python3 scripts/verify_boot_images.py --boot-a ... --boot-b ...` 复核 `KPMF` 双系统表与 `UNXNFAT1` 一致性。

> **重要提示**：
> - 更新引导镜像后，开机选 `macOS` 时**直接选第一项 `Boot`**（或等待 1 秒自动引导）即可，**不要**选第二项 `Initialize macOS Data and boot`，否则会清空重构 macOS 的 Data 卷。
> - `boot_a` / `boot_b`（192 MB）仅存放引导与内核驱动，**不会影响**你硬盘上 512GB 的 `macos` 分区和安卓 `userdata` 分区。

---

## 三、澎湃 OS 系统更新（如升级澎湃 OS 4）后的恢复方法

1. **升级方式注意**：
   - 可以使用系统内 **OTA 更新** 或卡刷完整包；
   - **切勿**使用电脑线刷并勾选 `flash_all`（全清脚本会破坏分区表并抹掉 `macos` 分区）。
2. **OTA 更新后的现象**：
   - OTA 会把新版本安卓 `boot` 刷入另一个槽位并切换默认启动槽位，开机将暂时直接进入新版澎湃 OS，双系统菜单暂时消失；
   - **你 512GB 的 `macos` 分区和数据仍然完整保留在硬盘上**。
3. **1 分钟无损恢复双系统**：
   - 从新版澎湃 OS 卡刷包/线刷包中提取出新的原厂 `boot.img`；
   - 使用 `kShimC4sheng-3OS/packer/make_boot.py` 将**新版安卓 `boot.img`** 与**现成的单系统 macOS 镜像 `sheng-huanmeng-*.img`** 重新合成为新的双系统 `boot_a`；
   - 刷入当前活动槽位即可恢复双系统菜单，macOS 内部数据、软件和驱动全部原封不动。

---

## 四、恢复纯原厂安卓（卸载双系统菜单）

如需退回纯原厂安卓单系统启动，只需刷回你备份的原厂 `boot_a-stock.img`：

```bash
fastboot flash boot_a boot_a-stock.img
fastboot reboot
```
