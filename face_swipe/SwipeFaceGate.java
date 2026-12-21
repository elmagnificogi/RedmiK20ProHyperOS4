package raphael.face;

import android.os.SystemClock;
import android.view.InputDevice;
import android.view.MotionEvent;

import com.android.keyguard.KeyguardUpdateMonitor;
import com.android.systemui.biometrics.UdfpsController;
import com.android.systemui.deviceentry.data.repository.DeviceEntryFaceAuthRepositoryImpl;
import com.android.systemui.deviceentry.domain.interactor.SystemUIDeviceEntryFaceAuthInteractor;
import com.android.systemui.deviceentry.shared.FaceAuthUiEvent;
import com.android.systemui.shade.NotificationPanelViewController;
import com.android.systemui.statusbar.policy.KeyguardStateControllerImpl;

/**
 * One physical lock-screen swipe may initiate one normal face request.
 * Never grant an unlock here. All authentication checks stay in SystemUI.
 */
public final class SwipeFaceGate {
    private static final FaceAuthUiEvent PRIMARY =
        FaceAuthUiEvent.FACE_AUTH_UPDATED_PRIMARY_BOUNCER_SHOWN_OR_WILL_BE_SHOWN;
    private static final long MAX_WAIT_MS = 800;
    private static final int KEYGUARD = 1;
    private static final int IDLE = 0, TRACKING = 1, SWIPED = 2, QUEUED = 3, THEME_RELEASED = 4;
    private static Object themeView;
    private static float themeX, themeY;

    private static int state;
    private static NotificationPanelViewController panel;
    private static KeyguardUpdateMonitor monitor;
    private static int user, device;
    private static long downTime, expires, lastFingerprintDown = -1;
    private static float startX, startY;

    private SwipeFaceGate() {}

    public static synchronized void reset() {
        state = IDLE;
        panel = null;
        themeView = null;
        monitor = null;
        expires = 0;
    }

    public static synchronized void fingerprintDown() {
        reset();
        lastFingerprintDown = SystemClock.uptimeMillis();
    }

    private static boolean finger(MotionEvent e, int action) {
        return e.getActionMasked() == action && e.getPointerCount() == 1
            && e.isFromSource(InputDevice.SOURCE_TOUCHSCREEN)
            && e.getToolType(0) == MotionEvent.TOOL_TYPE_FINGER
            && e.getDeviceId() > 0
            && (e.getFlags() & (MotionEvent.FLAG_WINDOW_IS_OBSCURED
                | MotionEvent.FLAG_WINDOW_IS_PARTIALLY_OBSCURED)) == 0;
    }

    private static boolean eligible() {
        if (monitor == null || panel == null || panel.mDozing || panel.mDozingOnDown
                || !monitor.mDeviceInteractive || monitor.mGoingToSleep
                || !monitor.isKeyguardVisible() || monitor.mKeyguardGoingAway
                || monitor.mSwitchingUser || monitor.mAlternateBouncerShowing
                || monitor.mSelectedUserInteractor.getSelectedUserId() != user
                || monitor.getUserUnlockedWithFinger(user) || monitor.getUserCanSkipBouncer(user)
                || monitor.isSimPinSecure() || monitor.mFaceAuthInteractor == null) return false;
        KeyguardStateControllerImpl keyguard = panel.mKeyguardStateController;
        if (!keyguard.mShowing || keyguard.mOccluded || keyguard.mCanDismissLockScreen
                || keyguard.mKeyguardGoingAway || keyguard.mKeyguardFadingAway) return false;
        UdfpsController udfps = monitor.mAuthController.mUdfpsController;
        return udfps == null || !udfps.mOnFingerDown;
    }

    // Called from initDownStates, only for ACTION_DOWN. Never record PIN input.
    public static synchronized void down(NotificationPanelViewController p, MotionEvent e) {
        reset();
        if (p.mBarState != KEYGUARD || !finger(e, MotionEvent.ACTION_DOWN)
                || e.getDownTime() <= lastFingerprintDown) return;
        KeyguardUpdateMonitor m = p.mStatusBarKeyguardViewManager.mKeyguardUpdateManager;
        if (m == null || m.mPrimaryBouncerIsOrWillBeShowing || m.mPrimaryBouncerFullyShown) return;
        monitor = m;
        panel = p;
        user = m.mSelectedUserInteractor.getSelectedUserId();
        if (!eligible()) {
            reset();
            return;
        }
        device = e.getDeviceId();
        downTime = e.getDownTime();
        startX = e.getX();
        startY = e.getY();
        state = TRACKING;
    }

    // MAML handles the swipe instead of the notification panel. Capture the original
    // action before AwesomeLockScreenView converts CANCEL/OUTSIDE to UP for navigation.
    public static synchronized void themeTouch(Object view, MotionEvent e) {
        if (state != TRACKING || e.getDownTime() != downTime || e.getDeviceId() != device) return;
        int action = e.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN && finger(e, action)) {
            themeView = view;
            themeX = e.getX();
            themeY = e.getY();
        } else if (e.getPointerCount() != 1 || action == MotionEvent.ACTION_POINTER_DOWN) {
            reset();
        } else if (action == MotionEvent.ACTION_CANCEL || action == MotionEvent.ACTION_OUTSIDE) {
            // A parent intercept may still finish a valid stock-panel swipe.
            themeView = null;
        } else if (action == MotionEvent.ACTION_UP && themeView == view) {
            if (!finger(e, action) || !(themeY - e.getY() > Math.max(panel.mTouchSlop,
                    Math.abs(e.getX() - themeX))) || !eligible()) {
                reset();
                return;
            }
            state = THEME_RELEASED;
            expires = SystemClock.elapsedRealtime() + 200;
        }
    }

    // Only a matching MAML unlock command can turn the release into a request.
    // Camera, flashlight and other shortcuts with an intent cannot do this.
    public static synchronized void themeUnlock(Object view, Object intent) {
        if (state != THEME_RELEASED) return;
        if (view == null || view != themeView || intent != null
                || SystemClock.elapsedRealtime() > expires || !eligible()) {
            reset();
            return;
        }
        themeView = null;
        state = SWIPED;
        expires = SystemClock.elapsedRealtime() + MAX_WAIT_MS;
    }

    // Called only on the accepted, non-expanding, non-false keyguard fling.
    public static void swipe(NotificationPanelViewController p, MotionEvent e,
                             float x, float y, boolean cancelled) {
        SystemUIDeviceEntryFaceAuthInteractor early = null;
        synchronized (SwipeFaceGate.class) {
            float dy = startY - y;
            if (state != TRACKING || p != panel || cancelled || p.mMotionAborted
                    || p.mExpandingFromHeadsUp || !p.mInitialTouchFromKeyguard || !finger(e, MotionEvent.ACTION_UP)
                    || e.getDeviceId() != device || e.getDownTime() != downTime
                    || !(dy > Math.max(p.mTouchSlop, Math.abs(x - startX))) || !eligible()) {
                reset();
                return;
            }
            state = SWIPED;
            expires = SystemClock.elapsedRealtime() + MAX_WAIT_MS;
            // Some builds show the bouncer mid-drag. Its earlier request was blocked.
            if (monitor.mPrimaryBouncerIsOrWillBeShowing) early = monitor.mFaceAuthInteractor;
        }
        if (early != null) early.runFaceAuth(PRIMARY, false);
    }

    private static boolean ready(DeviceEntryFaceAuthRepositoryImpl repo) {
        return SystemClock.elapsedRealtime() <= expires && eligible()
            && monitor.mPrimaryBouncerIsOrWillBeShowing && monitor.mFaceAuthInteractor.repository == repo;
    }

    // Only the ordinary primary-bouncer path may enqueue. Never fall back to face detection.
    public static synchronized boolean enqueue(DeviceEntryFaceAuthRepositoryImpl repo,
                                                FaceAuthUiEvent event) {
        if (event != PRIMARY || state != SWIPED) return false;
        if (!ready(repo)) {
            reset();
            return false;
        }
        state = QUEUED;
        return true;
    }

    // Main-dispatcher coroutine, before allocating a signal or marking auth as running.
    public static synchronized boolean begin(DeviceEntryFaceAuthRepositoryImpl repo,
                                              FaceAuthUiEvent event) {
        if (state != QUEUED || event != PRIMARY) return false;
        boolean ok = ready(repo);
        reset();
        return ok;
    }
}
