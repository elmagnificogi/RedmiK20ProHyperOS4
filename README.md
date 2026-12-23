# Redmi K20 Pro HyperOS 4 修复

这是 Redmi K20 Pro（raphael）刷入 HyperOS 4.0.0.16 移植包后的修复仓库。

适用原包：Coolapk 开发者 KameYuki 基于 Xiaomi 17（pudding）`OS4.0.0.16.XPCCNXM` 的 raphael 移植包。

当前包含这些内容：

1. **锁屏自动亮度修复**：建议安装，也可直接刷入修正刷机包
2. **人脸解锁修正**：上滑后再扫脸，并隐藏锁屏人脸图标
3. **红外误识别修正**：把移植包里误写成 `true` 的 `support_ir` 改回 `false`
4. **FIDO 扫码选装模块**：只有需要扫描电脑上的 `FIDO:/` 通行密钥二维码时再装
5. **纯黑下拉修复**：把通知栏背景改回纯黑，快捷开关改回黑色，去掉通知文字的额外加粗，并让下拉头部图标/文字跟着背景亮暗切换
6. **iorapd 崩溃缓解**：关掉这台 4.14 内核上会循环崩溃的 iorapd

## [v1.3.0 下载](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/tag/v1.3.0)

按需选择 Magisk 模块，安装后重启。**两个下拉包只选一个**。这次没有更新完整 ROM。

- 首次使用纯黑下拉，选 [下拉资源包](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.3.0/raphael_black_shade_resources.zip)。包括通知配色、字重和 15% 黑色遮罩，不含修改 SystemUI 的头部换色代码。
- 已装下拉 v1.9 且缺少 `RaphaelShadeDim.apk`，只装 [下拉遮罩增量包](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.3.0/raphael_shade_dim.zip)。原模块已有该文件的手机不用再装。
- [人脸唤醒资源包](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.3.0/raphael_face_wake_resources.zip) 仅清空普通亮屏唤醒列表。已装人脸 v1.2 无需重复安装。强制上滑后才识别的 [v1.3 候选补丁源码](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.3.0/raphael_face_swipe-v1.3-source.zip) 不能直接刷入。
- [iorapd v1.1](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.3.0/raphael_log_mitigations.zip) 用于缓解该移植包的 iorapd 循环崩溃。

[SHA-256 校验值](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.3.0/SHA256SUMS.txt) 覆盖以上 5 个 ZIP。资源 APK 与手机实装文件一致，资源版使用独立模块 ID，未在干净系统上单独刷入测试。旧版人脸和下拉完整包中的 SystemUI 未通过签名校验，本次只发布签名有效的资源和开发源码。附件由 [打包脚本](scripts/package_release_resources.py) 生成。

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

已经刷过系统的手机，可以安装 [`raphael_disable_ir.zip`](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.2.0/raphael_disable_ir.zip) 后重启。准备重刷的，直接刷 [v1.2.0](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/tag/v1.2.0) 里的修正包。这个修正包同时包含亮度、人脸和红外三项修正。已经刷过系统、只想补人脸解锁行为的，也可以单独装下面的 Magisk 模块。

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

## 人脸解锁

HyperOS 4 锁屏亮屏就会弹出 K20 Pro 前摄做面部识别，锁屏上还有一张人脸图标。这台机器更适合上滑进入解锁界面后再扫脸。

仓库现有的 v1.2 模块只拦了普通亮屏。实机上充电动画、锁屏遮挡状态变化仍能启动识别，之前排队的请求也可能在下一次亮屏时执行。[v1.3](face_swipe/README.md) 要求先有锁屏上滑，随后进入密码界面，指纹按下时取消本次请求。

[`face_magisk/raphael_faceunlock_swipe.zip`](face_magisk/raphael_faceunlock_swipe.zip) 是实机已装的 v1.3。没有 ROM 平台私钥时，用 [`face_swipe/package_magisk.py`](face_swipe/package_magisk.py) 把原 SystemUI 的签名块插回未签名包再打 Magisk zip；用 AOSP 测试证书签名会开机循环。构建步骤见 [`face_swipe/README.md`](face_swipe/README.md)。

v1.2 的改动如下。

- 清空 `config_face_auth_wake_up_triggers`，拦截普通唤醒事件
- 保留密码界面显示时的人脸请求
- 隐藏锁屏人脸图标
- 替换 `MiuiSystemUI.apk`，清掉对应 dalvik 缓存

v1.3 在此基础上替换带上滑门控的 `MiuiSystemUI.apk`。模块会挂载以下文件。

- `/product/overlay/RaphaelFaceUnlockSwipe.apk`
- `/system_ext/priv-app/MiuiSystemUI/MiuiSystemUI.apk`

overlay 源码在 [`face_overlay/`](face_overlay/)。这个模块和纯黑下拉模块都会替换同一份 `MiuiSystemUI.apk`；两份都装时，后挂载的那份会盖住先挂载的。纯黑下拉 v1.9 的 SystemUI 更新，里面同时带了下拉头部颜色修正。

## iorapd 崩溃缓解

Redmi K20 Pro 的 4.14 内核没有 `/dev/iorap_dev`。HyperOS 4 仍会拉起 `iorapd`，随后不断崩溃写 log。

当前模块 `raphael_log_mitigations` v1.1 会：

- `setprop persist.sys.stability.PrereadEnable false`
- `stop iorapd`

在 [v1.3.0](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/tag/v1.3.0) 下载 `raphael_log_mitigations.zip`，安装后重启。禁用模块不会自动恢复之前的持久化预读属性。

## 选装：FIDO 扫码改走 Google

这台移植机的底层仍是原厂 MIUI 12.5 的 FIDO 安全芯片程序。HyperOS 4 的小米扫一扫遇到 `FIDO:/` 二维码时，会交给对不上的小米 FIDO 组件，随后卡住失败。

选装模块 [`raphael_fido_gms.zip`](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.1.0/raphael_fido_gms.zip) 会把这类二维码改交给 Google Play 服务，并优先使用 Google 密码管理器。它不会写进修正刷机包，不需要的人可以不装。

详细说明见 [`optional/raphael_fido_gms/README.md`](optional/raphael_fido_gms/README.md)。下载地址：[v1.1.0 Release](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/tag/v1.1.0)

## 纯黑下拉

HyperOS 4 下拉通知栏会在黑色壁纸上再叠一层灰色模糊遮罩，截图里大约是 `#1F1F1F`；启用中的快捷开关是系统默认蓝色 `#0099FF`；通知标题和正文都带了 `bold`。这些值写在 `MiuiSystemUI` 和 `MIUISystemUIPlugin` 里，主题包改不到字重，开关颜色也没有跟上。浅色应用上放下拉时，头部时钟、运营商和快捷入口也容易仍是白色。

当前模块 `raphael_a_black_shade` v1.9 的修正内容：

- 保留原来的下拉遮罩路径，不再把深色背景抬成灰色
- SystemUI 启用中的快捷开关底色改为黑色，浅色和深色模式都覆盖
- 通知标题改为常规字形、字重 500；正文改为常规字形、字重 400
- 锁屏电池条改回顶部电量条样式，并保持背景模糊
- `MiuiQSHeaderView` 按 `DarkIconDispatcher` 的 `mDarkIntensity` 切换时钟、日期、运营商和快捷入口颜色：浅色遮罩用黑色，深色遮罩用白色

仓库原有的 `raphael_black_shade.zip` 是 v1.9 完整包。v1.3.0 Release 提供下拉资源包和遮罩增量包。以下为 v1.9 原来的挂载文件。

- `/product/overlay/RaphaelBlackShadeSystemUI.apk`
- `/product/overlay/RaphaelBlackShadePlugin.apk`
- `/system_ext/priv-app/MiuiSystemUI/MiuiSystemUI.apk`

源码在 [`shade_overlay/`](shade_overlay/)，构建命令是 `node scripts/build_black_shade.js`。`rom/` 里也放了这两个 overlay，方便以后写进刷机包。

v1.0 把通知标题/正文样式里的字号和颜色写成了对 SystemUI 资源的引用，通知布局 inflate 失败，消息通知不再显示。v1.1 改成直接写 `16sp`/`13sp` 和具体颜色。真正铺在下拉窗口上的灰色来自 `shade_dim_color=#59555555`，叠在纯黑壁纸上大约是 `#1F1F1F`。v1.2 把 SystemUI 和插件里的这个颜色都改成透明/`#000000`。后续版本改成替换 SystemUI，用来保住原来的遮罩路径，并让头部文字/图标跟着背景亮暗切换。

### 白底下拉过亮

这台 K20 Pro 实测下拉时 `ShadeBlendBlurController` 的 `combined=1.0`，`ShadeWindowBlurController` 的 `windowBlurRatio=0.0`。单独改 `shade_dim_color` 没有效果。原模块把 `shade_blend_colors` 设成全透明，白色页面下拉后仍接近纯白。

[下拉混色补丁](shade_overlay/dim/res/values/arrays.xml) 沿用 `raphael_a_black_shade` 模块。新增的 [RaphaelShadeDim.apk](shade_magisk/system/product/overlay/RaphaelShadeDim.apk) 覆盖 `shade_blend_colors`、`shade_blend_colors_bionics`，以及长按通知二级界面使用的 `window_background_blend_colors`、`window_background_blend_colors_bionics`。颜色为 `#26000000`，混合模式为 `3`。下拉完全展开和长按通知后大约叠加 15% 的黑色，纯黑背景不会被抬灰，其他深色背景也会略微变暗。通知卡片和快捷开关配色不变。通知栏和控制中心共用这组下拉资源。

实测同一白底页面，屏幕左右两侧背景像素的灰度中位数从 250 和 253 降到 213 和 216，收起通知栏后两侧仍为 255。这里记录的是截图像素值，范围为 0 到 255。测试时背景模糊已开启，仿生模式已关闭。

现有 `raphael_black_shade.zip` 仍是 v1.9，单独刷回这个 ZIP 会丢掉增量补丁。已安装 v1.9 的手机只需在原模块的 `system/product/overlay/` 里增加 `RaphaelShadeDim.apk` 后重启，保留原有文件。要回退，移出这一份新增资源并重启。无需替换 SystemUI。重启后，下面两条查询都应返回 `#26000000`、`3`。

```powershell
adb shell cmd overlay lookup com.android.systemui com.android.systemui:array/shade_blend_colors
adb shell cmd overlay lookup com.android.systemui com.android.systemui:array/window_background_blend_colors
```

单独重建资源包时，在仓库根目录执行以下命令。首次构建会在 Git 已忽略的 `_work/shade_dim/` 创建该资源包专用的本地签名文件。更新同一资源包时请沿用原签名，勿提交签名文件。

```powershell
python -B scripts/build_shade_dim.py --jdk D:/JSDK --build-tools D:/Android/Sdk/build-tools/33.0.2 --android-jar D:/Android/Sdk/platforms/android-33-ext5/android.jar
```

## 目录

- `magisk/`：锁屏自动亮度 Magisk 模块
- `overlay/`：亮度模块 overlay 的源码
- `rom/`：写入刷机包的修正 overlay 和红外配置
- `ir_magisk/`：关闭误开红外标记的 Magisk 模块
- `face_magisk/`：人脸解锁 Magisk 模块
- `face_overlay/`：人脸解锁 overlay 源码
- `face_swipe/`：v1.3 上滑门控源码和 Magisk 打包脚本
- `shade_magisk/`：纯黑下拉 Magisk 模块
- `shade_overlay/`：纯黑下拉 overlay 源码
- `log_mitigations/`：关闭 iorapd 的 Magisk 模块
- `scripts/`：生成曲线、替换 overlay 数组、打包下拉 overlay 的脚本
- `optional/`：选装模块。目前只有 FIDO 扫码模块

## 说明

- 原作者刷机包本身没有被覆盖，修正结果是单独保存的
- 亮度修复针对锁屏唤醒后自动亮度掉到最低档的问题
- FIDO 模块是选装项，默认不启用
- 蓝牙 LHDC、前摄补光、FM 等原包遗留问题不在这次修复范围内
