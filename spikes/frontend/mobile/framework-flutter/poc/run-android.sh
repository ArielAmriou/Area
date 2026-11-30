#!/usr/bin/env bash
# Start the Android emulator (if needed) and run the Flutter app on it.
# Usage: ./run-android.sh [AVD_NAME]   (default: Pixel_7)
set -euo pipefail

AVD="${1:-Pixel_7}"
SDK="${ANDROID_HOME:-$HOME/Android/Sdk}"
ADB="$SDK/platform-tools/adb"
EMULATOR="$SDK/emulator/emulator"

cd "$(dirname "$0")"

if ! "$ADB" devices | grep -q '^emulator-'; then
    echo "Starting emulator $AVD..."
    # -gpu host: the software renderer crashes (SIGILL) once Flutter draws
    nohup "$EMULATOR" -avd "$AVD" -gpu host >/tmp/emulator-"$AVD".log 2>&1 &
fi

echo "Waiting for the emulator to boot..."
"$ADB" wait-for-device
until [ "$("$ADB" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; do
    sleep 1
done

DEVICE="$("$ADB" devices | awk '/^emulator-/{print $1; exit}')"
echo "Running app on $DEVICE..."
flutter run -d "$DEVICE"
