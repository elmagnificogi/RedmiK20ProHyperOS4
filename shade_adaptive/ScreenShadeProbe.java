import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;

public class ScreenShadeProbe {
    public static void main(String[] args) {
        if (args.length < 1) {
            System.out.println("DARK");
            return;
        }
        Bitmap bitmap = BitmapFactory.decodeFile(args[0]);
        if (bitmap == null) {
            System.out.println("DARK");
            return;
        }
        int width = bitmap.getWidth();
        int height = bitmap.getHeight();
        long total = 0;
        int count = 0;
        int startY = Math.max(1, height / 12);
        int endY = Math.max(startY + 1, height - height / 10);
        for (int y = startY; y < endY; y += 24) {
            for (int x = 16; x < width - 16; x += 24) {
                int pixel = bitmap.getPixel(x, y);
                int r = Color.red(pixel);
                int g = Color.green(pixel);
                int b = Color.blue(pixel);
                total += (r * 299 + g * 587 + b * 114) / 1000;
                count++;
            }
        }
        bitmap.recycle();
        int average = count == 0 ? 0 : (int) (total / count);
        System.out.println(average >= 150 ? "LIGHT" : "DARK");
    }
}
