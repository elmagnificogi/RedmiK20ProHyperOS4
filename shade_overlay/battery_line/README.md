# Raphael 原生顶部电量条

适用于 Redmi K20 Pro 的 HyperOS 4，需已有支持顶部电量条的 SystemUI 和电量样式 2。独立 Magisk 模块只覆盖 SystemUI 的 `dimen/battery_line_height` 与 `drawable/battery_indicator`，不包含启动脚本、悬浮窗或 SystemUI 本体。

原高度 1.5dp 在 440 dpi 下为 4px。实测状态栏图标上移 4px 时顶部会完全裁掉这条线。v1.1 保留 8px 容器，仅绘制下半部的 4px。正常时占第 5 至 8 行，上移 4px 时占第 1 至 4 行。系统继续控制电量比例、颜色及防烧屏位移。全屏应用和下拉面板隐藏状态栏时不强制显示。

已验证的 [v1.1 安装包](../../optional/raphael_battery_line-v1.1.zip) 可直接在 Alpha 中安装。需要重新构建时，在 G:\HyperOS 下执行

```powershell
python RedmiK20ProHyperOS4/scripts/build_battery_line.py --jdk _work/tools/jdk/jdk-21.0.13.1+2 --build-tools _work/tools/bt/android-37/android-37.0 --android-jar _work/tools/plat/android-34/android.jar
```

输出位于仓库的 `_work/battery_line/raphael_battery_line.zip`。本地签名文件保留在同一目录，不随模块发布。使用 Alpha 安装后重启。在 Alpha 中停用此模块并重启即可恢复原高度。

检查资源生效和电量样式

```sh
adb shell cmd overlay lookup com.android.systemui com.android.systemui:dimen/battery_line_height
adb shell settings get system battery_indicator_style
```

预期读数为 8px 和 2，前者是容器高度，可见线宽应为 4px。解锁后在桌面跨分钟观察状态栏移动，并确认通知栏收起后仍可看到绿条。
