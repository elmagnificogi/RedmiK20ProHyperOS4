#!/system/bin/sh
MODDIR=${0%/*}

# Wait for package manager and storage.
i=0
while [ $i -lt 60 ]; do
  pm path com.xiaomi.scanner >/dev/null 2>&1 && break
  i=$((i + 1))
  sleep 1
done

SCANNER_APK=$(pm path com.xiaomi.scanner 2>/dev/null | head -n 1 | sed "s/^package://")
if [ -n "$SCANNER_APK" ] && [ -f "$MODDIR/scanner.apk" ]; then
  chcon u:object_r:apk_data_file:s0 "$MODDIR/scanner.apk"
  umount "$SCANNER_APK" 2>/dev/null
  mount --bind "$MODDIR/scanner.apk" "$SCANNER_APK"
  chcon u:object_r:apk_data_file:s0 "$SCANNER_APK"
  SCANNER_DIR=${SCANNER_APK%/*}
  rm -rf "$SCANNER_DIR/oat" 2>/dev/null
  rm -rf /data/dalvik-cache/arm64/*xiaomi.scanner* 2>/dev/null
  am force-stop com.xiaomi.scanner >/dev/null 2>&1
fi

pm disable-user --user 0 com.fido.asm >/dev/null 2>&1

settings put secure credential_service "com.google.android.gms/com.google.android.gms.auth.api.credentials.credman.service.PasswordAndPasskeyService"
settings put secure credential_service_primary "com.google.android.gms/com.google.android.gms.auth.api.credentials.credman.service.PasswordAndPasskeyService"
