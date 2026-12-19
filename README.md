# Redmi K20 Pro HyperOS 4 修复

这是 Redmi K20 Pro（raphael）刷入 HyperOS 4.0.0.16 移植包后的修复仓库。

适用原包：Coolapk 开发者 KameYuki 基于 Xiaomi 17（pudding）`OS4.0.0.16.XPCCNXM` 的 raphael 移植包。

当前包含这些内容：

1. **锁屏自动亮度修复**：建议安装，也可直接刷入修正刷机包
2. **人脸解锁修正**：上滑后再扫脸，并隐藏锁屏人脸图标
3. **红外误识别修正**：把移植包里误写成 `true` 的 `support_ir` 改回 `false`
4. **FIDO 扫码选装模块**：只有需要扫描电脑上的 `FIDO:/` 通行密钥二维码时再装

## 锁屏自动亮度

锁屏后唤醒屏幕时，如果开启自动亮度，屏幕会先变亮，再切到自动亮度，随后变得非常暗，几乎看不清。固定亮度唤醒则正常。

实机排查结果：

- 锁屏唤醒阶段，光线传感器经常只报到大约 `0～1 lux`
- 原包 product overlay 会把这个读数映射到最低亮度，大约 `0.0085`
- nits 表只有 58 项，和 108 项的 lux / backlight 表对不上

修复内容：把 `0～25 lux` 的自动亮度下限抬到大约 `0.15`，并把 nits 表补成 108 项。`25 lux` 以上仍沿用原来的曲线。

提供两种用法，效果相同：

1. **Magisk 模块**：不用重刷系统，适合已经刷过原包的手机
2. **刷入修正后的完整刷机包**

下载地址：[v1.0.0 Release](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/tag/v1.0.0)

完整修正刷机包大约 4.75 GiB，超过 GitHub 单个 Release 附件 2 GiB 上限，所以 Release 里是 3 个分卷。合并方法和校验值见该 Release 说明，以及 [`SHA256SUMS.txt`](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.0.0/SHA256SUMS.txt)。

### 方法一：安装 Magisk 模块

1. 手机已 root，并打开 Magisk
2. 安装 [`raphael_autobrightness_fix.zip`](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.0.0/raphael_autobrightness_fix.zip)
3. 重启
4. 打开自动亮度，锁屏后再唤醒，确认屏幕能看清

模块会挂载：

`/product/overlay/RaphaelAutoBrightnessFix.apk`

如需撤销，在 Magisk 里禁用该模块并重启即可。

### 方法二：刷入修正刷机包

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

## 红外误识别

KameYuki 这套 HyperOS 4 移植包把 `raphael.xml` / `raphaelin.xml` 里的 `support_ir` 留成了 `true`。Redmi K20 Pro 本身没有红外发射器，这个标记是从小米 17 配置带过来的。

修正内容：

- `/product/etc/device_features/raphael.xml`
- `/product/etc/device_features/raphaelin.xml`
- `/vendor/etc/device_features/raphael.xml`

这三处都改成 `support_ir = false`。仓库里对应文件在 [`rom/device_features/`](rom/device_features/)。

已经刷过系统的手机，可以安装 [`raphael_disable_ir.zip`](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.2.0/raphael_disable_ir.zip) 后重启。准备重刷的，直接刷 [v1.2.0](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/tag/v1.2.0) 里的修正包。这个修正包同时包含亮度、人脸和红外三项修正。

完整修正包分卷：

- `Raphael_HyperOS4.0.0.16_V2.5_KameYuki_ir_fix.zip.001`
- `Raphael_HyperOS4.0.0.16_V2.5_KameYuki_ir_fix.zip.002`
- `Raphael_HyperOS4.0.0.16_V2.5_KameYuki_ir_fix.zip.003`

Windows 合并：

```bat
copy /b Raphael_HyperOS4.0.0.16_V2.5_KameYuki_ir_fix.zip.001+Raphael_HyperOS4.0.0.16_V2.5_KameYuki_ir_fix.zip.002+Raphael_HyperOS4.0.0.16_V2.5_KameYuki_ir_fix.zip.003 Raphael_HyperOS4.0.0.16_V2.5_KameYuki_ir_fix.zip
```

合并后完整包大小应为 `4999013321` 字节，SHA-256 应为：

`B4BFED96B83F5C3700343EDFEA6AF8118888D4914E12F50A9017C1A3A4E2C61F`

## 选装：FIDO 扫码改走 Google

这台移植机的底层仍是原厂 MIUI 12.5 的 FIDO 安全芯片程序。HyperOS 4 的小米扫一扫遇到 `FIDO:/` 二维码时，会交给对不上的小米 FIDO 组件，随后卡住失败。

选装模块 [`raphael_fido_gms.zip`](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.1.0/raphael_fido_gms.zip) 会把这类二维码改交给 Google Play 服务，并优先使用 Google 密码管理器。它不会写进修正刷机包，不需要的人可以不装。

详细说明见 [`optional/raphael_fido_gms/README.md`](optional/raphael_fido_gms/README.md)。下载地址：[v1.1.0 Release](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/tag/v1.1.0)

## 目录

- `magisk/`：锁屏自动亮度 Magisk 模块
- `overlay/`：亮度模块 overlay 的源码
- `rom/`：写入刷机包的修正 overlay 和红外配置
- `ir_magisk/`：关闭误开红外标记的 Magisk 模块
- `scripts/`：生成曲线和替换 overlay 数组的脚本
- `optional/`：选装模块。目前只有 FIDO 扫码模块

## 说明

- 原作者刷机包本身没有被覆盖，修正结果是单独保存的
- 亮度修复针对锁屏唤醒后自动亮度掉到最低档的问题
- FIDO 模块是选装项，默认不启用
- 蓝牙 LHDC、前摄补光、FM 等原包遗留问题不在这次修复范围内
