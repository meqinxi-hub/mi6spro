# 上游跟进与 Issue / PR 跟踪（`v21` 基线）

## 0. `v21` 跟踪的上游基线与合入清单（2027-01-02）

| 仓库 | 基线 / 精确 Commit | 合并与状态说明 |
| :--- | :--- | :--- |
| `UniXNU/UniXNU` | `upstream/main` `c2ed8a26` → `e49f7556` | 完整合并 `#486`（ObjC++ NativeMetal 构建）、`#482`、`#460`（arm64e LSE），cherry-pick `#464/#465`（非缓存页刷线/Normal-NC）、`#480`（5 项 Turnip 修复）、`#479`（AppSync） |
| `UniXNU/UniXNU-sheng` | `c8e61186` | 合入 `#419`（SM8550 `FEAT_TLBIRANGE`）、`#409`（`AppleSmartBatteryPack`/`Bank`）、`#415`（USB Audio 预链接与 xHCI slot 390）、`#416`（可选宽迟滞硬件旁路限流，融合 `#385` 三固件快充）；新增 `BootReset.c` 16K 对齐 `SDAM48` 永久清零、34 进程 `vmm-hide`（1024 B）、OPPO `#548` Finder 修复 |
| `UniXNU/NativeMetal` | `origin/main` `ad9c3c7` → `2e598781` | 完整同步 `#119/#143/#146/#156/#163/#164/#178/#179/#182/#190`，叠加 3 笔本地调优（`ir3_nosalu` VALU/常量分区 + `NMV2AirMemCache` LRU），16K 签名 CDHash `bdba959e13d99c0974f3f2229d95c4264b918387` |
| `UniXNU/DarwinBoot` | `9331c3bf` | 居中 202×240 抗锯齿纯白苹果 Logo RLE + 移除右下角绿块 + 切出 MMU 前整帧 PoC 刷缓存 |
| `UniXNU/ArmCpu` | `origin/main` `eac4e926` | 同步 `#18`（SPI 槽位 24→64） |
| `UniXNU/GopFramebuffer` | `4191e033` | 合入 `#37`（硬件唤醒防残留 standby）；跳过缺板级后端的 `#36` |
| `UniXNU/ShengUfs` | `origin/main` `e66c36f` → `a341591e` | 同步 `#26`（可配自旋阈值）与 `#33`，保留 `#29/#30` 与 `"macos"` 第一优先级 |
| `UniXNU/Ath12kWifi` | `08c570cc` | 合入 `#36`（开放热点清旧 WPA）+ `#35`（AWDL HWDP 同步回收 / 冷重启 / WoW & MHI M3 恢复），保留 802.1X |
| `UniXNU/QcomDwc3` | `origin/main` `7a21e1b` → `78096c89` | 同步 `#7`（UCSI 主机保护）+ `#10`（xHCI IR2 等时音频） |
| `UniXNU/QcomIris` | `origin/main` `9ed2ac7` → `7cc880c0` | 同步 `#7` + `#6`（暂停会话保活）+ `#8`（HEVC Main10）+ `#13`（超时恢复） |
| **明确跳过（未完成/Draft/高风险）** | — | `UniXNU #475`（Draft 27.3.1）、`GopFramebuffer #36`（缺板级后端）、NPU/Metal 4 ML（`#365/#400/#402`、`#168-#170`）、PSCI 深睡/USB 断电（`ArmCpu #19`、`QcomDwc3 #9`）、A6xx 系列（`NativeMetal #191-#194`）、`ShengUfs #31/#32`、`QcomIris #10` |

## 0.5 历史 `v19` 跟踪的上游基线（2026-12-30）

| 仓库 | 基线 Commit | 合并情况 |
| :--- | :--- | :--- |
| `UniXNU/UniXNU` | `bd69c18` (`main`) | **已完整合并**（含 `#450/#452/#461` Touch ID 运行时与 PowerLog 重启） |
| `UniXNU/UniXNU-sheng` | `d08f67e` (`main`) | **已完整合并**（含 DPU 4 层直扫 `#355/#359/#370`、Touch ID `#353/#354`），保留 120W 原生快充表与紧缩温控/温和突发调度 |
| `UniXNU/NativeMetal` | `2ff51c4` (`main`) + `#134/#157/#117/#152` | **已完整同步至 `2ff51c4`**（`#137/#138/#140/#144/#145/#153/#155`）并叠加内存级 IR3 LRU 缓存 |
| `UniXNU/Adreno740` | `9bf9160` (`main`) | **与主线完全对齐**（含 `#47/#48`） |
| `UniXNU/GopFramebuffer` | `9c23b50` (`main`) | **与主线完全对齐**（含 `#31/#32/#33` + 4 层 DPU 直扫） |
| `UniXNU/AppleKeyStoreState` | `25b0619` (`main`) | **与主线完全对齐**（含 `#13` BioUnlock + selector 42） |
| `UniXNU/Ath12kWifi` | `247804b` (`main`) + `#24/#25/#27` | 同步 `#28/#31`，保留 802.1X / AWDL / STA 省电 |
| `UniXNU/NativeTouchID` | `efd6177` (`main`) | 已作为子模块引入 |

## 1. 历史 `v18.4` 跟踪的上游基线（2026-12-27）

| 仓库 | 基线 Commit | 合并情况 |
| :--- | :--- | :--- |
| `UniXNU/UniXNU` | `ef97191f` (`main`) | **已完整合并 `upstream/main`**（含 #435 8 个 arm64e 补丁、`__NATIVE_RODATA` 映射修复、SMBFS prelink 等 39 个落后提交） |
| `UniXNU/UniXNU-sheng` | `82b9ecf` (`main`) | **已完整合并 `upstream/main`**（80 个提交：QcomCamera / Virtual UVC、AKS keybag、#291 MMIO 排空、#279 `dpu-vblank`、#273 麦克风 2ms 等） |
| `zus12873/unixnu-huanmeng` | `299faf45` (`main`) | 幻梦主仓 12-23 后无新提交；其 PR 直接推到了 `UniXNU` 上游（#444、Adreno #46 等） |
| `UniXNU/NativeMetal` | 基于 `6620131`（v15 稳版） | **未直接跟 `upstream/main` 的 `13fdbea`**（上游 #131 把 main 回退到 `349bfcf` 以隔离 fuxi 改动，会丢掉 sheng 所需修复），而是手工保留 v15 基底 cherry-pick 所需 PR |
| `UniXNU/GopFramebuffer` | `94af491` + `#21` (`68d383b`) | 合入上游 `#22`–`#30` 及 `#21` MMIO 保护 |
| `UniXNU/Adreno740` | `f24b2ab` + `#46` | 合入 `#41`–`#45`、`#46` 和 `#35` |

## 2. `v18.4` 已合入的 Open PR 清单

| 仓库 | PR | 说明 | 当前在 `v18.4` 的状态 |
| :--- | :--- | :--- | :--- |
| `UniXNU/UniXNU` | `#438` | IOServicePM queue activation / arm64e thunk | 已合入代码，正常运行 |
| `UniXNU/UniXNU` | `#441` | TouchCoalesce header | 已合入（纯 header） |
| `UniXNU/UniXNU` | `#442` | daemon E-core placement | 已合入，`sched-daemon-ecore=1` 开启 |
| `UniXNU/UniXNU` | `#444` | icon-cache semantic hash | 已在 `upstream/main` 中 |
| `UniXNU/UniXNU-sheng` | `#260` | 蓝牙 sleep-quiesced 电源请求 | 已合入代码（未开整机平台休眠） |
| `UniXNU/UniXNU-sheng` | `#261` | Wi-Fi 802.1X Enterprise | 已合入（连同 Ath12kWifi `#24`） |
| `UniXNU/UniXNU-sheng` | `#262` | `kern.unixnu_awdl_dp_mode` sysctl | 已合入 |
| `UniXNU/UniXNU-sheng` | `#294` | WillSleep 充电温控切 `CHG_ONLY` | 已合入 |
| `UniXNU/UniXNU-sheng` | `#325` | PCIe0 GCC `GDSC_SLEEP_ENA_VOTE` 清除与 retention | 已合入 |
| `UniXNU/UniXNU-sheng` | `#323` | 电池/快充/`KeyStoreProbe` refkey / text-fixups 调整 | 已合入（补了缺失的 `ShengChargeAuth.h` 字段），但 `aks-keybag`/`aks-refkey` 默认不开 |
| `UniXNU/UniXNU-sheng` | `#326` | 屏幕旋转、加速度计、虚拟键盘、`ShengTabletUI` | 代码已合入，`als`/`orient` 默认关闭，未打包 `ShengTabletUI.app` |
| `UniXNU/NativeMetal` | `#122` | 计算 barrier 不可行时不退出 | 已合入（缓存 tag 改为 `v122-barrier1`） |
| `UniXNU/NativeMetal` | `#134` | FMA 计算着色器路由到 VALU (`ir3_nosalu`) | 已合入并编译进驱动 |
| `UniXNU/NativeMetal` | `#136` | PM4 scratch 延迟分配 | 已合入并编译进驱动 |
| `UniXNU/GopFramebuffer` | `#21` | 时钟门控时保护 MDP MMIO | 已合入 |
| `UniXNU/Adreno740` | `#45` / `#46` / `#35` | ring marker 顺序 / 显示唤醒等待 / dropViews 泄漏 | 全部合入并在 `v18.4` 稳定运行 |
| `UniXNU/QcomIris` | `#4` / `#5` | AV1 解码 / HEVC 编码修复 | 已合入（`3944d59`） |
| `UniXNU/Ath12kWifi` | `#24` / `#25` / `#27` | 802.1X / AWDL ROC / 省电 peer 恢复 | 已合入（连同已合主线的 `#26`） |

## 3. 尚未合入/评估中的上游项（后续候选）

- **`UniXNU/UniXNU#427`**：`power-bridge` 同步系统设置充电上限到 `kern.unixnu_charge_limit`（用户态工具，改起来快，注意固定充电上限会关闭高温充电旁路）。
- **`UniXNU/UniXNU#448` / `UniXNU-sheng#327`**：4K shared-region / dyld pager 修复（仅适用于 4K 内核，当前原生 16K 不需要）。
- **`UniXNU/UniXNU-sheng#301`**：真 60Hz 面板时序切换（需配 `GopFramebuffer#25`，改面板 VFP；可先用 `vsync=60` 降 WindowServer 渲染频率）。
- **`UniXNU/UniXNU-sheng#437` / `UniXNU#437`**：platform sleep hook（高风险项，暂不默认启用）。

## 4. 历史经验与主动避坑清单（实机验证）

- **平台休眠 `platform-sleep=1`**：内核 `PE_builtin_boot_args` 内建默认是 `=1`；若要彻底关闭必须显式在 `unixnu.toml` 写 `platform-sleep=0`（不写不会关）。电池低电量模式（`pmset -b lowpowermode 1`）经实机验证安全且降温明显。
- **`kern.unixnu_sleep_psci` 不是布尔值**：它是 PSCI 原始状态码，设 `1` 非法（`power_state=0x1`），深睡只可用 `0`（WFI）或 `0x40000004`（核掉电，十进制 `1073741828`）。
- **`kern.unixnu_ufs_ah8` 单位是毫秒**：写 `1` 是 1ms 休眠导致 UFS 超时风暴，保持 `0`。
- **`wifi_aspm=1` 与 `awdl=1` 不能同开**：会导致 Wi-Fi TCP 重传超时断流，`wifi_aspm` 保持 `0`。
- **`dpu-ubwc=2` / `als=2` / `aks-keybag=1` / `aks-refkey=1` / `gpu-ifpc=1`**：在本机 16GB 实机上分别引发看门狗复位、SMMU/传感器卡死、钥匙串 MACF 冲突、IFPC 掉电黑屏，默认参数中全部不开启。
- **刷写 `VROOTKEY` 必须完整 395 字节**：所有自定义编译内核在打包前都必须过 `scripts/patch_kernel_vroot_uuid.py` 或 `scripts/build_v18_4_images.py`。
