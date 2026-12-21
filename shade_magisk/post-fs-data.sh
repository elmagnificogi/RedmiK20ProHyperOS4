#!/system/bin/sh
rm -rf /data/dalvik-cache/arm64/*MiuiSystemUI* /data/dalvik-cache/arm64/*systemui*
rm -rf /data/misc/apexdata/com.android.art/dalvik-cache/arm64/*MiuiSystemUI*
rm -rf /data/misc/apexdata/com.android.art/dalvik-cache/arm64/*systemui*
settings put system battery_indicator_style 2
settings put secure background_blur_enable 1
