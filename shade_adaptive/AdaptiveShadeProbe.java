import android.app.WallpaperColors;
import android.app.WallpaperManager;
import android.content.Context;
import android.graphics.Color;
import android.os.Looper;

public class AdaptiveShadeProbe {
    private static Context systemContext() throws Exception {
        if (Looper.myLooper() == null) {
            Looper.prepareMainLooper();
        }
        Class<?> activityThread = Class.forName("android.app.ActivityThread");
        Object thread = activityThread.getMethod("systemMain").invoke(null);
        return (Context) activityThread.getMethod("getSystemContext").invoke(thread);
    }

    public static void main(String[] args) {
        try {
            Context context = systemContext();
            WallpaperManager wallpaperManager = WallpaperManager.getInstance(context);
            int flag = WallpaperManager.FLAG_SYSTEM;
            if (args.length > 0 && "lock".equals(args[0])) {
                flag = WallpaperManager.FLAG_LOCK;
            }
            WallpaperColors colors = wallpaperManager.getWallpaperColors(flag);
            boolean light = false;
            if (colors != null) {
                light = (colors.getColorHints() & WallpaperColors.HINT_SUPPORTS_DARK_TEXT) != 0;
                if (!light) {
                    Color primary = colors.getPrimaryColor();
                    if (primary != null) {
                        int argb = primary.toArgb();
                        int r = (argb >> 16) & 0xff;
                        int g = (argb >> 8) & 0xff;
                        int b = argb & 0xff;
                        int luminance = (r * 299 + g * 587 + b * 114) / 1000;
                        light = luminance >= 160;
                    }
                }
            }
            System.out.println(light ? "LIGHT" : "DARK");
        } catch (Throwable ignored) {
            System.out.println("DARK");
        }
    }
}
