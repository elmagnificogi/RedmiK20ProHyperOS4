"""Build an unsigned SystemUI candidate from a private Apktool 2.12.1 working copy."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GATE = "Lraphael/face/SwipeFaceGate;"
PANEL = "Lcom/android/systemui/shade/NotificationPanelViewController;"
REPO = "Lcom/android/systemui/deviceentry/data/repository/DeviceEntryFaceAuthRepositoryImpl;"
EVENT = "Lcom/android/systemui/deviceentry/shared/FaceAuthUiEvent;"
MON = "Lcom/android/keyguard/KeyguardUpdateMonitor;"
INTER = "Lcom/android/systemui/deviceentry/domain/interactor/SystemUIDeviceEntryFaceAuthInteractor;"
AUTH = REPO[:-1] + "$authenticate$2;"
RESET = f"invoke-static {{}}, {GATE}->reset()V"
FINGER = f"invoke-static {{}}, {GATE}->fingerprintDown()V"
APKTOOL_SHA = "66cf4524a4a45a7f56567d08b2c9b6ec237bcdd78cee69fd4a59c8a0243aeafa"
PLATFORM = "c9009d01ebf9f5d0302bc71b2fe9aa9a47a432bba17308a3111b75d7b2149025"
APK_PATH = "system/system_ext/priv-app/MiuiSystemUI/MiuiSystemUI.apk"
# Exact source shapes (LF-normalized), including the registers used at each insertion.
TARGETS = {
    "AwesomeLockScreenView": "c976f2ee0ebcb24e6983da7d7dc68c01f81f1be38c84f32214df4f2234332a13",
    "AwesomeLockScreen": "f9870ae60a6b33fdb54acc88f6cd855bbd8c3b687ed44d99c1344afe89a2c993",
    "NotificationPanelViewController": "e75f16858121ae9c10fd4bafbf7b4ed3e83b2c725dab833e3c0033fa34cf32d1",
    "DeviceEntryFaceAuthRepositoryImpl": "3cd9726fa621899886097f054178b4f14fcfc5ef7922085217b0dd3378829dc7",
    "DeviceEntryFaceAuthRepositoryImpl$authenticate$2": "4d8bc806e910a14ba7df4c6294b50df919a2a6a8897dfc6970e60084e5ca6d26",
    "SystemUIDeviceEntryFaceAuthInteractor": "edbb7c52287506a4d4015f25d73b8c1181e39049800cac32318cb2f27fa4b31e",
    "KeyguardUpdateMonitor": "75d240f330aeeaf1d3962dbbbd714292ffd1f725808546216b908d0ca2a0a522",
    "KeyguardUpdateMonitor$13": "7a857f98f1de9bbfb15b88f992a204be5f08317cfa6934129671ef18101abf2b",
    "KeyguardStateControllerImpl": "b54ef7af1d41b07e1989658f902b78fb99577976a32a6f670c7feca05b3df86e",
    "KeyguardService$2": "db38f15964c8a62ecd76b21c64eefa4b8abc4dca42bd39aa2af1f6cc3de22539",
    "BaseFingerPrintManager": "731f8f2850018186827a93544c20b3ba2f19c3989faf6cc7f963c972233832dd",
    "MiuiGxzwIconView": "845224ca64dee8f8e12c532e99c5d1016dbad9f887d609dd07e3c2952cbc4294",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def run(*args, **kwargs):
    return subprocess.run(list(map(str, args)), check=True, **kwargs)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def classes(tree):
    return {p.relative_to(root).as_posix()[:-6]: p
            for root in tree.glob("smali*") if root.is_dir() for p in root.rglob("*.smali")}


def transform(index):
    changed = {}
    for name, digest in TARGETS.items():
        hits = [p for n, p in index.items() if n.rsplit("/", 1)[-1] == name]
        require(len(hits) == 1, f"Missing/ambiguous class {name}: {hits}")
        path = hits[0]
        text = path.read_text(encoding="utf-8")
        require(hashlib.sha256(text.encode()).hexdigest() == digest,
                f"Unrecognized {name}; check ROM and Apktool version before porting")
        changed[name] = (path, text)

    def after(cls, anchor, code):
        path, src = changed[cls]
        require(src.count(anchor) == 1, f"{cls}: expected one {anchor!r}")
        changed[cls] = (path, src.replace(anchor, anchor + "\n    " + code))

    def entry(cls, method, code):
        src = changed[cls][1]
        pattern = (r"(?m)^\.method [^\n]* " + re.escape(method)
                   + r"\n    \.locals \d+(?:\n    \.annotation [^\n]*\n    \.end annotation)?")
        match, = re.findall(pattern, src)
        after(cls, match, code)

    np = "NotificationPanelViewController"
    after(np, f"iput v1, p0, {PANEL}->mDownY:F",
          f"invoke-static {{p0, p1}}, {GATE}->down({PANEL}Landroid/view/MotionEvent;)V")
    entry("AwesomeLockScreenView", "onTouchEvent(Landroid/view/MotionEvent;)Z",
          f"invoke-static {{p0, p1}}, {GATE}->themeTouch(Ljava/lang/Object;Landroid/view/MotionEvent;)V")
    entry("AwesomeLockScreen", "unlocked(Landroid/content/Intent;I)V",
          "iget-object v0, p0, Lcom/miui/keyguard/AwesomeLockScreen;->mLockscreenView:"
          "Lcom/miui/keyguard/awesome/AwesomeLockScreenView;\n    "
          f"invoke-static {{v0, p1}}, {GATE}->themeUnlock(Ljava/lang/Object;Ljava/lang/Object;)V")
    # Within endMotionEvent, AFTER the aborted/fully expanded early returns.
    # v21 = keyguard showing, v6 = expand, v1 = final isFalseTouch result.
    after(np, f"invoke-virtual {{v0, v3, v1, v2}}, {PANEL}->isFalseTouch(IFF)Z\n\n    move-result v1",
          f"""if-eqz v21, :raphael_no_swipe
    if-nez v6, :raphael_no_swipe
    if-nez v1, :raphael_no_swipe
    invoke-static/range {{p0 .. p4}}, {GATE}->swipe({PANEL}Landroid/view/MotionEvent;FFZ)V
    :raphael_no_swipe""")
    entry("DeviceEntryFaceAuthRepositoryImpl", f"requestAuthenticate({EVENT}Z)V",
          f"""invoke-static {{p0, p1}}, {GATE}->enqueue({REPO}{EVENT})Z
    move-result v0
    if-nez v0, :raphael_allowed
    return-void
    :raphael_allowed
    const/4 p2, 0x0""")
    # Recheck once on main before changing _isAuthRunning or touching the sensor.
    after("DeviceEntryFaceAuthRepositoryImpl$authenticate$2",
          "invoke-static {p1}, Lkotlin/ResultKt;->throwOnFailure(Ljava/lang/Object;)V",
          f"""iget-object v0, p0, {AUTH}->this$0:{REPO}
    iget-object v2, p0, {AUTH}->$uiEvent:{EVENT}
    invoke-static {{v0, v2}}, {GATE}->begin({REPO}{EVENT})Z
    move-result v0
    if-nez v0, :raphael_start
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;
    return-object v0
    :raphael_start""")

    for method in ("onStartedGoingToSleep(I)V", "onStartedWakingUp(IZ)V", "onScreenTurnedOff()V"):
        entry("KeyguardService$2", method, RESET)
    entry("KeyguardUpdateMonitor", "handleUserSwitching(ILjava/lang/Runnable;)V", RESET)
    entry("KeyguardUpdateMonitor", "onFingerprintAuthenticated(IZ)V", FINGER)
    entry("BaseFingerPrintManager", "onFpsPointerDown()V", FINGER)
    entry("MiuiGxzwIconView", "onTouchDown()V", FINGER)
    entry("SystemUIDeviceEntryFaceAuthInteractor", "onUdfpsSensorTouched()V",
          FINGER + f"\n    invoke-virtual {{p0}}, {INTER}->onPrimaryBouncerUserInput()V")
    after("KeyguardUpdateMonitor", f"iput-boolean p1, p0, {MON}->mKeyguardGoingAway:Z",
          "if-eqz p1, :raphael_not_leaving\n    " + RESET + "\n    :raphael_not_leaving")
    after("KeyguardUpdateMonitor$13", "if-eq v0, p0, :cond_f",
          "if-nez p0, :raphael_showing\n    " + RESET + "\n    :raphael_showing")
    after("KeyguardStateControllerImpl", f"iput-boolean p2, v0, {MON}->mKeyguardOccluded:Z",
          "if-eqz p1, :raphael_clear\n    if-eqz p2, :raphael_visible\n    :raphael_clear\n    "
          + RESET + "\n    :raphael_visible")
    return changed


# Compile-only declarations. Assert each member against the decoded ROM before building.
TYPES = {
    "com.android.systemui.shade.NotificationPanelViewController": """
        int mBarState, mTouchSlop;
        boolean mDozing, mDozingOnDown, mMotionAborted, mInitialTouchFromKeyguard, mExpandingFromHeadsUp;
        KeyguardStateControllerImpl mKeyguardStateController;
        StatusBarKeyguardViewManager mStatusBarKeyguardViewManager;""",
    "com.android.systemui.statusbar.phone.StatusBarKeyguardViewManager": """
        KeyguardUpdateMonitor mKeyguardUpdateManager;""",
    "com.android.systemui.statusbar.policy.KeyguardStateControllerImpl": """
        boolean mShowing, mOccluded, mCanDismissLockScreen, mKeyguardGoingAway, mKeyguardFadingAway;""",
    "com.android.keyguard.KeyguardUpdateMonitor": """
        boolean mDeviceInteractive, mGoingToSleep, mKeyguardGoingAway, mSwitchingUser;
        boolean mAlternateBouncerShowing, mPrimaryBouncerIsOrWillBeShowing, mPrimaryBouncerFullyShown;
        AuthController mAuthController;
        SelectedUserInteractor mSelectedUserInteractor;
        SystemUIDeviceEntryFaceAuthInteractor mFaceAuthInteractor;
        boolean isKeyguardVisible() { return visible; }
        boolean isSimPinSecure() { return sim; }
        boolean getUserUnlockedWithFinger(int id) { return fingerprint; }
        boolean getUserCanSkipBouncer(int id) { return skip; }""",
    "com.android.systemui.user.domain.interactor.SelectedUserInteractor": """
        int getSelectedUserId() { return user; }""",
    "com.android.systemui.biometrics.AuthController": "UdfpsController mUdfpsController;",
    "com.android.systemui.biometrics.UdfpsController": "boolean mOnFingerDown;",
    "com.android.systemui.deviceentry.data.repository.DeviceEntryFaceAuthRepositoryImpl": "",
    "com.android.systemui.deviceentry.domain.interactor.SystemUIDeviceEntryFaceAuthInteractor": """
        DeviceEntryFaceAuthRepositoryImpl repository;
        void runFaceAuth(FaceAuthUiEvent event, boolean fallback) { calls++; }""",
    "com.android.systemui.deviceentry.shared.FaceAuthUiEvent": "",
}
TEST_FIELDS = {
    "KeyguardUpdateMonitor": "public boolean visible, fingerprint, skip, sim;",
    "SelectedUserInteractor": "public int user;",
    "SystemUIDeviceEntryFaceAuthInteractor": "public int calls;",
}


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def make_stubs(index, out):
    names = {n.split(".")[-1]: "L" + n.replace(".", "/") + ";" for n in TYPES}
    names.update({"int": "I", "boolean": "Z", "void": "V"})
    imports = "".join(f"import {n};\n" for n in TYPES)
    for full, body in TYPES.items():
        package, name = full.rsplit(".", 1)
        actual = index[full.replace(".", "/")].read_text(encoding="utf-8")
        require(actual.startswith(".class public "), f"non-public {full}")
        lines = [f"package {package};", imports, f"public class {name} {{", TEST_FIELDS.get(name, "")]
        if name == "FaceAuthUiEvent":
            members = re.findall(r"(?m)^\.field public static final enum (\w+):", actual)
            require(len(members) >= 24, "Missing face triggers")
            lines.extend(f"public static final FaceAuthUiEvent {m} = new FaceAuthUiEvent();" for m in members)
        for line in body.strip().splitlines():
            kind, rest = line.strip().split(" ", 1)
            if "(" in rest:
                method, args = rest.split("(", 1)
                params = "".join(names[x.strip().split(" ")[0]] for x in args.split(")")[0].split(",") if x)
                desc = f"{method}({params}){names[kind]}"
                require(re.search(r"(?m)^\.method public (?:final )?" + re.escape(desc) + "$", actual), desc)
            else:
                for field in rest.rstrip(";").split(", "):
                    desc = f"{field}:{names[kind]}"
                    require(re.search(r"(?m)^\.field public (?:final )?" + re.escape(desc) + "$", actual), desc)
            lines.append("public " + line.strip())
        write(out / (name + ".java"), "\n".join(lines) + "\n}\n")


def build(args):
    tree = args.out / "decoded"
    tool = args.apktool.resolve()
    require(sha(tool) == APKTOOL_SHA, "Expected the official Apktool 2.12.1 jar")
    java = args.jdk / "bin/java.exe"
    bt = args.build_tools
    require(not args.out.exists(), "Use a new output directory for each build")
    args.out.mkdir(parents=True)
    cmd = [java, "-Xmx3g", "-jar", tool]
    run(*cmd, "d", "-r", "-j", "6", "-o", tree, args.apk)
    index = classes(tree)
    changed = transform(index)
    stubs = args.out / "stubs"
    make_stubs(index, stubs)
    api = args.out / "api"
    code = args.out / "code"
    dex = args.out / "dex"
    for folder in (api, code, dex):
        folder.mkdir()
    javac = [args.jdk / "bin/javac.exe", "--release", "8", "-encoding", "UTF-8", "-g:none"]
    run(*javac, "-d", api, *sorted(stubs.glob("*.java")))
    run(*javac, "-cp", os.pathsep.join(map(str, (api, args.android_jar))),
        "-d", code, HERE / "SwipeFaceGate.java")
    run(java, "-cp", bt / "lib/d8.jar", "com.android.tools.r8.D8", "--min-api", "23",
        "--lib", args.android_jar, "--classpath", api, "--output", dex,
        *sorted(code.rglob("*.class")))
    require(len(list(dex.glob("*.dex"))) == 1, "Unexpected policy dex count")
    for path, text in changed.values():
        write(path, text)
    unsigned = args.out / "policy-unsigned.apk"
    run(*cmd, "b", "-j", "6", "-o", unsigned, tree)
    with zipfile.ZipFile(unsigned, "a") as apk:
        require("classes4.dex" not in apk.namelist(), "Unexpected base multidex")
        require(not any(n.endswith((".RSA", ".DSA", ".EC", ".SF")) for n in apk.namelist()),
                "Unexpected signing metadata in unsigned build")
        apk.write(dex / "classes.dex", "classes4.dex", compress_type=zipfile.ZIP_STORED)
    candidate = args.out / "MiuiSystemUI-unsigned.apk"
    run(bt / "zipalign.exe", "-p", "4", unsigned, candidate)
    run(bt / "zipalign.exe", "-c", "-p", "4", candidate)
    with zipfile.ZipFile(args.apk) as before, zipfile.ZipFile(candidate) as after:
        for name in before.namelist():
            if name.startswith("META-INF/") or name.endswith((".dex", "/")):
                continue
            require(before.read(name) == after.read(name), "Changed " + name)
        require(after.testzip() is None, "Invalid APK")
    print("Source SHA-256:", sha(args.apk))
    print("Unsigned APK (not for installation):", candidate, sha(candidate))


def package(args):
    # Only a valid signature for the phone's own platform may enter the module.
    bt = args.build_tools
    result = run(args.jdk / "bin/java.exe", "-jar", bt / "lib/apksigner.jar",
                 "verify", "--min-sdk-version", "33", "--print-certs", args.signed,
                 stdout=subprocess.PIPE, text=True)
    certs = re.findall(r"certificate SHA-256 digest: ([a-fA-F0-9]+)", result.stdout)
    require(certs == [PLATFORM], "Not signed by the target ROM platform")
    run(bt / "zipalign.exe", "-c", "-p", "4", args.signed)
    def content(path):
        with zipfile.ZipFile(path) as z:
            require(len(set(z.namelist())) == len(z.namelist()), "Duplicate names")
            return {n: hashlib.sha256(z.read(n)).digest() for n in z.namelist()
                    if not n.startswith("META-INF/") and not n.endswith("/")}
    expected = content(args.out / "MiuiSystemUI-unsigned.apk")
    require("classes4.dex" in expected and expected == content(args.signed),
            "Signed contents do not match this build")
    require(expected["classes4.dex"] == hashlib.sha256((args.out / "dex/classes.dex").read_bytes()).digest(),
            "Unexpected policy dex")
    base = ROOT / "face_magisk"
    output = args.out / "raphael_faceunlock_swipe-v1.3.zip"
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as z:
        z.write(args.signed, APK_PATH)
        z.write(HERE / "module.prop", "module.prop")
        for name in ("system/product/overlay/RaphaelFaceUnlockSwipe.apk",
                     "system/system_ext/priv-app/MiuiSystemUI/oat/.replace", "post-fs-data.sh"):
            data = (base / name).read_bytes()
            if name.endswith(".sh"):
                data = data.replace(b"\r\n", b"\n")
            z.writestr(name, data)
    print(output, sha(output))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jdk", type=Path, required=True, help="JDK 17 directory")
    p.add_argument("--build-tools", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--apk", type=Path)
    p.add_argument("--apktool", type=Path)
    p.add_argument("--android-jar", type=Path)
    p.add_argument("--signed", type=Path, help="Package a platform-signed APK from the same output directory")
    a = p.parse_args()
    if a.signed:
        package(a)
    else:
        if not all((a.apk, a.apktool, a.android_jar)):
            p.error("building requires --apk, --apktool and --android-jar")
        build(a)
