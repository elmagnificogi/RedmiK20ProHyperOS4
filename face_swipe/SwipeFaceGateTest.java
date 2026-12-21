package raphael.face;

import android.os.SystemClock;
import android.view.MotionEvent;
import com.android.keyguard.KeyguardUpdateMonitor;
import com.android.systemui.biometrics.*;
import com.android.systemui.deviceentry.data.repository.DeviceEntryFaceAuthRepositoryImpl;
import com.android.systemui.deviceentry.domain.interactor.SystemUIDeviceEntryFaceAuthInteractor;
import com.android.systemui.deviceentry.shared.FaceAuthUiEvent;
import com.android.systemui.shade.NotificationPanelViewController;
import com.android.systemui.statusbar.phone.StatusBarKeyguardViewManager;
import com.android.systemui.statusbar.policy.KeyguardStateControllerImpl;
import com.android.systemui.user.domain.interactor.SelectedUserInteractor;

public final class SwipeFaceGateTest {
    static final FaceAuthUiEvent PRIMARY =
        FaceAuthUiEvent.FACE_AUTH_UPDATED_PRIMARY_BOUNCER_SHOWN_OR_WILL_BE_SHOWN;
    static final DeviceEntryFaceAuthRepositoryImpl repo = new DeviceEntryFaceAuthRepositoryImpl();
    static NotificationPanelViewController panel;
    static KeyguardUpdateMonitor m;
    static MotionEvent down, up;
    static int tests;

    static void check(boolean ok, String message) {
        if (!ok) throw new AssertionError(message);
        tests++;
    }
    static void setup() {
        SwipeFaceGate.reset();
        SystemClock.now += 2000;
        panel = new NotificationPanelViewController();
        panel.mBarState = 1;
        panel.mTouchSlop = 24;
        panel.mInitialTouchFromKeyguard = true;
        panel.mKeyguardStateController = new KeyguardStateControllerImpl();
        panel.mKeyguardStateController.mShowing = true;
        panel.mStatusBarKeyguardViewManager = new StatusBarKeyguardViewManager();
        m = new KeyguardUpdateMonitor();
        panel.mStatusBarKeyguardViewManager.mKeyguardUpdateManager = m;
        m.mSelectedUserInteractor = new SelectedUserInteractor();
        m.mDeviceInteractive = m.visible = true;
        m.mAuthController = new AuthController();
        m.mAuthController.mUdfpsController = new UdfpsController();
        m.mFaceAuthInteractor = new SystemUIDeviceEntryFaceAuthInteractor();
        m.mFaceAuthInteractor.repository = repo;
        down = new MotionEvent(0, SystemClock.now);
        up = new MotionEvent(1, SystemClock.now);
    }
    static void touch() { SwipeFaceGate.down(panel, down); }
    static void lift() { SwipeFaceGate.swipe(panel, up, 510, 500, false); }
    static void gesture() { touch(); lift(); }
    static final Object view = new Object();
    static void themeDown() {
        touch();
        SwipeFaceGate.themeTouch(view, down);
        up.y = 500;
    }
    static void themeRelease() {
        themeDown();
        SwipeFaceGate.themeTouch(view, up);
    }
    static boolean request() {
        m.mPrimaryBouncerIsOrWillBeShowing = true;
        return SwipeFaceGate.enqueue(repo, PRIMARY);
    }
    static boolean start() { return SwipeFaceGate.begin(repo, PRIMARY); }

    public static void main(String[] args) throws Exception {
        int reasons = 0;
        for (java.lang.reflect.Field f : FaceAuthUiEvent.class.getFields()) {
            FaceAuthUiEvent event = (FaceAuthUiEvent) f.get(null);
            setup();
            m.mPrimaryBouncerIsOrWillBeShowing = true;
            check(!SwipeFaceGate.enqueue(repo, event), "automatic: " + f.getName());
            check(!SwipeFaceGate.begin(repo, event), "unqueued: " + f.getName());
            if (event != PRIMARY) {
                setup(); gesture(); m.mPrimaryBouncerIsOrWillBeShowing = true;
                check(!SwipeFaceGate.enqueue(repo, event), "foreign event after swipe: " + f.getName());
            }
            reasons++;
        }
        setup(); gesture();
        check(request(), "accepted swipe -> primary bouncer");
        check(!request(), "duplicate bouncer");
        check(start() && !start() && !request(), "one camera start per swipe");
        setup(); touch();
        check(!request(), "bouncer during drag must wait for up");
        lift();
        check(m.mFaceAuthInteractor.calls == 1 && request() && start(), "early bouncer on valid release");
        setup(); m.mPrimaryBouncerIsOrWillBeShowing = true; gesture();
        check(!request(), "already in password screen");
        setup(); gesture();
        check(!SwipeFaceGate.enqueue(repo, PRIMARY), "no password screen");
        setup(); gesture(); SystemClock.now += 801;
        check(!request(), "late bouncer");
        setup(); gesture(); request(); SystemClock.now += 801;
        check(!start(), "stale coroutine");
        setup(); gesture(); m.mPrimaryBouncerIsOrWillBeShowing = true;
        check(!SwipeFaceGate.enqueue(new DeviceEntryFaceAuthRepositoryImpl(), PRIMARY), "different repository");
        setup(); touch(); SwipeFaceGate.fingerprintDown(); lift();
        check(!request(), "fingerprint during drag");
        setup(); SwipeFaceGate.fingerprintDown(); gesture();
        check(!request(), "same fingerprint touch");
        setup(); gesture(); request(); SwipeFaceGate.fingerprintDown();
        check(!start(), "fingerprint before dispatch");
        setup(); gesture(); request(); SwipeFaceGate.reset();
        check(!start(), "reset on sleep, wake, user change or bouncer exit");
        setup(); touch(); SwipeFaceGate.swipe(panel, up, 510, 500, true);
        check(!request(), "cancelled");
        setup(); touch(); SwipeFaceGate.swipe(panel, up, 510, 1710, false);
        check(!request(), "downwards");
        setup(); touch(); SwipeFaceGate.swipe(panel, up, 510, 1590, false);
        check(!request(), "below slop");
        setup(); touch(); SwipeFaceGate.swipe(panel, up, 110, 1500, false);
        check(!request(), "sideways");
        Runnable[] invalidTouch = {
            () -> up.action = 3, () -> up.tool = 2, () -> up.device++, () -> up.count = 2,
            () -> up.source = 0, () -> up.downTime++, () -> up.flags = 1, () -> down.flags = 2,
            () -> down.device = 0, () -> down.tool = 3, () -> panel.mBarState = 0,
            () -> panel.mDozingOnDown = true, () -> panel.mInitialTouchFromKeyguard = false,
            () -> panel.mMotionAborted = true, () -> panel.mExpandingFromHeadsUp = true
        };
        for (int i = 0; i < invalidTouch.length; ++i) {
            setup(); invalidTouch[i].run(); gesture(); check(!request(), "invalid gesture " + i);
        }
        Runnable[] invalidState = {
            () -> m.mGoingToSleep = true, () -> m.mDeviceInteractive = false, () -> m.visible = false,
            () -> m.mKeyguardGoingAway = true, () -> m.mSwitchingUser = true,
            () -> m.mSelectedUserInteractor.user++, () -> m.mAlternateBouncerShowing = true,
            () -> m.fingerprint = true, () -> m.skip = true, () -> m.sim = true,
            () -> m.mAuthController.mUdfpsController.mOnFingerDown = true,
            () -> panel.mDozing = true, () -> panel.mKeyguardStateController.mOccluded = true,
            () -> panel.mKeyguardStateController.mKeyguardFadingAway = true,
            () -> panel.mKeyguardStateController.mCanDismissLockScreen = true,
            () -> panel.mKeyguardStateController.mShowing = false, () -> m.mFaceAuthInteractor = null
        };
        for (int i = 0; i < invalidState.length; ++i) {
            setup(); gesture(); invalidState[i].run(); check(!request(), "state before enqueue " + i);
            setup(); gesture(); request(); invalidState[i].run(); check(!start(), "state before hardware " + i);
        }
        setup(); gesture(); request(); m.mPrimaryBouncerIsOrWillBeShowing = false;
        check(!start(), "bouncer gone");
        setup(); gesture(); request(); touch(); check(!start(), "password input after request");
        // Replay the observed MAML path: unlock command at UP, bouncer request 44 ms later.
        setup(); themeRelease(); SwipeFaceGate.themeUnlock(view, null); SystemClock.now += 44;
        check(request() && start() && !start(), "MAML swipe and bouncer");
        setup(); themeRelease(); check(!request(), "MAML up without unlock");
        setup(); SwipeFaceGate.themeUnlock(view, null); check(!request(), "command without touch");
        setup(); themeRelease(); SwipeFaceGate.themeUnlock(view, new Object());
        check(!request(), "theme shortcut intent");
        setup(); themeRelease(); SwipeFaceGate.themeUnlock(new Object(), null);
        check(!request(), "other theme view");
        setup(); themeRelease(); SystemClock.now += 210; SwipeFaceGate.themeUnlock(view, null);
        check(!request(), "late unlock command");
        setup(); themeDown(); up.y=1590; SwipeFaceGate.themeTouch(view, up);
        SwipeFaceGate.themeUnlock(view, null); check(!request(), "theme tap");
        setup(); themeDown(); up.y=1900; SwipeFaceGate.themeTouch(view, up);
        SwipeFaceGate.themeUnlock(view, null); check(!request(), "theme downward");
        for (int action : new int[]{3,4,5}) {
            setup(); themeDown(); up.action=action; SwipeFaceGate.themeTouch(view, up);
            up.action=1; SwipeFaceGate.themeTouch(view, up); SwipeFaceGate.themeUnlock(view, null);
            check(!request(), "rewritten cancel, outside or multitouch " + action);
        }
        setup(); themeRelease(); SwipeFaceGate.fingerprintDown(); SwipeFaceGate.themeUnlock(view, null);
        check(!request(), "fingerprint during theme release");
        setup(); themeRelease(); SwipeFaceGate.themeUnlock(view, null); request();
        SwipeFaceGate.reset(); SystemClock.now += 13000; check(!start(), "old request on next wake");
        System.out.println("PASS: " + tests + " checks, " + reasons + " actual ROM face events");
    }
}
