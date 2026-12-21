"""Host-side event-order tests, using the same Java gate as the device candidate."""
from pathlib import Path
import argparse
import tempfile
from build import HERE, classes, make_stubs, run, transform, write

CLOCK = """package android.os;
public class SystemClock {
    public static long now;
    public static long elapsedRealtime() { return now; }
    public static long uptimeMillis() { return now; }
}"""
EVENT = """package android.view;
public class MotionEvent {
    public static final int ACTION_DOWN=0, ACTION_UP=1, ACTION_CANCEL=3, ACTION_OUTSIDE=4, ACTION_POINTER_DOWN=5, TOOL_TYPE_FINGER=1;
    public static final int FLAG_WINDOW_IS_OBSCURED=1, FLAG_WINDOW_IS_PARTIALLY_OBSCURED=2;
    public float x=500, y=1600;
    public int action, device=3, tool=1, flags, count=1, source=4098;
    public long downTime;
    public MotionEvent(int a, long t) { action=a; downTime=t; }
    public int getDeviceId() { return device; }
    public int getActionMasked() { return action; }
    public int getPointerCount() { return count; }
    public boolean isFromSource(int want) { return source==want; }
    public int getToolType(int index) { return tool; }
    public int getFlags() { return flags; }
    public float getX() { return x; }
    public float getY() { return y; }
    public long getDownTime() { return downTime; }
}"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path, help="unmodified Apktool 2.12.1 -r decoded directory")
    parser.add_argument("--jdk", type=Path, required=True)
    args = parser.parse_args()
    index = classes(args.tree)
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        patched = transform(index)
        print("Verified all", len(patched), "insertion targets against", args.tree, flush=True)
        make_stubs(index, tmp)
        write(tmp / "MotionEvent.java", EVENT)
        write(tmp / "SystemClock.java", CLOCK)
        write(tmp / "InputDevice.java", "package android.view; public class InputDevice { "
              "public static final int SOURCE_TOUCHSCREEN=4098; }")
        run(args.jdk / "bin/javac.exe", "--release", "8", "-encoding", "UTF-8", "-d", tmp,
            *tmp.glob("*.java"), HERE / "SwipeFaceGate.java", HERE / "SwipeFaceGateTest.java")
        run(args.jdk / "bin/java.exe", "-cp", tmp, "raphael.face.SwipeFaceGateTest")


if __name__ == "__main__":
    main()
