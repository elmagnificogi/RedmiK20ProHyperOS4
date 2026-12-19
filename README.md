# Redmi K20 Pro HyperOS 4 亮度修复

这是 Redmi K20 Pro（raphael）刷入 HyperOS 4.0.0.16 移植包后的锁屏自动亮度修复。

适用原包：Coolapk 开发者 KameYuki 基于 Xiaomi 17（pudding）`OS4.0.0.16.XPCCNXM` 的 raphael 移植包。

## 问题

锁屏后唤醒屏幕时，如果开启自动亮度，屏幕会先变亮，再切到自动亮度，随后变得非常暗，几乎看不清。固定亮度唤醒则正常。

实机排查结果：

- 锁屏唤醒阶段，光线传感器经常只报到大约 `0～1 lux`
- 原包 product overlay 会把这个读数映射到最低亮度，大约 `0.0085`
- nits 表只有 58 项，和 108 项的 lux / backlight 表对不上

## 修复内容

把 `0～25 lux` 的自动亮度下限抬到大约 `0.15`，并把 nits 表补成 108 项。`25 lux` 以上仍沿用原来的曲线。

提供两种用法，效果相同：

1. **Magisk 模块**：不用重刷系统，适合已经刷过原包的手机
2. **刷入修正后的完整刷机包**

下载地址：[v1.0.0 Release](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/tag/v1.0.0)

完整修正刷机包大约 4.75 GiB，超过 GitHub 单个 Release 附件 2 GiB 上限，所以 Release 里是 3 个分卷。合并方法和校验值见该 Release 说明，以及 [`SHA256SUMS.txt`](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.0.0/SHA256SUMS.txt)。

## 方法一：安装 Magisk 模块

1. 手机已 root，并打开 Magisk
2. 安装 [`raphael_autobrightness_fix.zip`](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.0.0/raphael_autobrightness_fix.zip)
3. 重启
4. 打开自动亮度，锁屏后再唤醒，确认屏幕能看清

模块会挂载：

`/product/overlay/RaphaelAutoBrightnessFix.apk`

如需撤销，在 Magisk 里禁用该模块并重启即可。

## 方法二：刷入修正刷机包

从 Release 下载这 3 个分卷：

- `Raphael_HyperOS4.0.0.16_V2.5_KameYuki_brightness_fix.zip.001`
- `Raphael_HyperOS4.0.0.16_V2.5_KameYuki_brightness_fix.zip.002`
- `Raphael_HyperOS4.0.0.16_V2.5_KameYuki_brightness_fix.zip.003`

Windows 合并：

```bat
copy /b Raphael_HyperOS4.0.0.16_V2.5_KameYuki_brightness_fix.zip.001+Raphael_HyperOS4.0.0.16_V2.5_KameYuki_brightness_fix.zip.002+Raphael_HyperOS4.0.0.16_V2.5_KameYuki_brightness_fix.zip.003 Raphael_HyperOS4.0.0.16_V2.5_KameYuki_brightness_fix.zip
```

合并后完整包大小应为 `5096932918` 字节，SHA-256 应为：

`67A800FE635BD91CC07A775E1747560EBD67363DE1C1D650AE2A73325F26BEB3`

刷入修正包后，如果手机上还装着 Magisk 模块，可以关掉模块，避免两层 overlay 叠在一起。

仓库里的 [`rom/AospFrameworkResOverlay.apk`](rom/AospFrameworkResOverlay.apk) 是写入该刷机包的修正 overlay，对应原包 product 分区中的 `/overlay/AospFrameworkResOverlay.apk`。

## 目录

- `magisk/`：可直接安装的 Magisk 模块
- `overlay/`：模块 overlay 的源码
- `rom/`：写入刷机包的修正 overlay
- `scripts/`：生成曲线和替换 overlay 数组的脚本

## 说明

- 原作者刷机包本身没有被覆盖，修正结果是单独保存的
- 这个修复针对锁屏唤醒后自动亮度掉到最低档的问题
- 蓝牙 LHDC、前摄补光、FM 等原包遗留问题不在这次修复范围内
