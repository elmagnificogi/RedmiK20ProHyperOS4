import android.app.WallpaperManager;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.os.Looper;

public class SetSolidWallpaper {
    private static Context systemContext() throws Exception {
        if (Looper.myLooper() == null) {
            Looper.prepareMainLooper();
        }
        Class<?> activityThread = Class.forName("android.app.ActivityThread");
        Object thread = activityThread.getMethod("systemMain").invoke(null);
        return (Context) activityThread.getMethod("getSystemContext").invoke(thread);
    }

    public static void main(String[] args) throws Exception {
        int color = Color.WHITE;
        if (args.length > 0 && "black".equals(args[0])) {
            color = Color.BLACK;
        }
        Context context = systemContext();
        Bitmap bitmap = Bitmap.createBitmap(1080, 2340, Bitmap.Config.ARGB_8888);
        bitmap.eraseColor(color);
        WallpaperManager.getInstance(context).setBitmap(bitmap);
        System.out.println("SET");
    }
}
