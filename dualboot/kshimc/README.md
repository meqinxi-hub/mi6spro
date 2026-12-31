# 黄金树极简双系统图形启动器（`kShimC4sheng-3OS` 二改）

本目录存放 `v20` 使用的自定义 `kShimC4` 图形双系统启动器源码、壁纸与配置，基于 [`KuriyamaMirai08/kShimC4sheng-3OS`](https://github.com/KuriyamaMirai08/kShimC4sheng-3OS) 二次精简定制。

## 主要特性
- **极简四项交互**：移除原版左侧大侧边栏、右侧大信息框及 Linux / 高级 / 设置 / 语言 / 设备信息等菜单，仅保留 **macOS**、**Android**、**重启**、**关机** 4 个音量键可切换选项。
- **黄金树全屏视觉**：`atlas_wallpaper.jpg`（`2400×1600` 基线 4:2:0 JPEG，`304 KB`）配合暖黑曜石半透明卡片 + 熔金渐变选中高亮，完整露出上半屏与中央黄金树。
- **固定默认启动 macOS（10 秒）**：`sheng_answers_defconfig` 开启 `CONFIG_KSHIM_MENU_CHINESE=y` 并关闭 `CONFIG_KSHIM_BOOT_LAST`（防止旧 SDAM 记忆覆盖默认项）；打包时使用 `--default linux --timeout-ms 10000`。

## 文件说明
- `menu_atlas.h` → 替换 `kShimC4sheng-3OS/vendor/kshim/src/ui/menu_atlas.h`
- `atlas_wallpaper.jpg` → 替换 `kShimC4sheng-3OS/vendor/kshim/src/ui/atlas_wallpaper.jpg`
- `sheng_answers_defconfig` → 放入 `kShimC4sheng-3OS/config/sheng_answers_defconfig`
- `build_runtime.py` → 替换 `kShimC4sheng-3OS/vendor/kshim/tools/build_runtime.py`（支持 `KSHIM_TOOLCHAIN_PREFIX` 指定 `nm`）

## macOS 下使用 `clang + ld.lld` 编译 4 MiB `kShimC.bin` 注意事项
1. **必须保留动态重定位表 `.relas`**：`kShimC4` 运行在 ABL 动态加载地址而非固定 `0x40200000`，依赖 `startup.S` 读取 `__reladyn_start__..__reladyn_end__` 中的 `R_AARCH64_RELATIVE` 表重定位静态指针。使用 `ld.lld` 时必须去掉 `-static` 并显式传 `-Wl,-shared -Wl,-z,notext`，编译后确认 `.relas` 含 ~1,519 条 8 字节对齐的 `R_AARCH64_RELATIVE`、`.gots` 为 0 字节。
2. **必须使用 GNU ELF 归档格式**：macOS 默认 `/usr/bin/ar` 和 `/usr/bin/ranlib` 会写入 BSD/Mach-O 符号表导致 `ld.lld` 报错未定义符号，需指定 `-DCMAKE_AR` / `-DCMAKE_RANLIB` 为 `llvm-ar --format=gnu`。
3. **裁剪尾部非运行段**：`llvm-objcopy -O binary kShimC.elf` 后截取前 `0x400000`（4 MiB，`.dynsym`/`.hash`/`.dynstr` 位于 `0x40600000` 之后），校验前 64 字节 ARM64 引导头与 `prebuilt/sheng-runtime.bin` 逐字节一致。
