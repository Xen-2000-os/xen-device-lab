#!/usr/bin/env bash
# Runs inside the booted emulator. Produces out/: shots, dumps, video, logcat, verdict.
set -uo pipefail
mkdir -p out/shots
PKG="${PKG:?}"; MONKEY="${MONKEY:-300}"
adb wait-for-device
adb shell getprop ro.product.cpu.abilist > out/abilist.txt
adb shell settings put global window_animation_scale 0
adb logcat -c
adb logcat -v time > out/logcat.txt 2>&1 &
LOGPID=$!
adb shell screenrecord --bit-rate 2000000 --time-limit 180 /sdcard/rec1.mp4 &
REC=$!
echo "install:" > out/steps.log
adb install -r -g app.apk >> out/steps.log 2>&1 || { echo "FAIL install" > out/verdict.txt; cat out/steps.log; }
if ! grep -q '^FAIL' out/verdict.txt 2>/dev/null; then
  adb shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >> out/steps.log 2>&1
  sleep 8
  python3 lab/steps.py steps.json out 2>&1 | tee -a out/steps.log
  if [ "${MONKEY}" != "0" ]; then
    echo "monkey $MONKEY:" >> out/steps.log
    adb shell monkey -p "$PKG" --throttle 150 --pct-syskeys 0 --ignore-security-exceptions -v "$MONKEY" > out/monkey.txt 2>&1 || true
    adb exec-out screencap -p > out/shots/zz-after-monkey.png
  fi
fi
sleep 2
adb shell pkill -INT screenrecord || true
wait $REC 2>/dev/null || true
sleep 2
adb pull /sdcard/rec1.mp4 out/video.mp4 >/dev/null 2>&1 || true
kill $LOGPID 2>/dev/null || true
adb shell dumpsys activity top | head -40 > out/top.txt 2>&1 || true
# crash scan (only our package / native crashes / ANR)
grep -nE "FATAL EXCEPTION|Fatal signal|ANR in $PKG|Process: $PKG" out/logcat.txt > out/crashes.txt || true
grep -nE "CRASH:|NOT RESPONDING" out/monkey.txt >> out/crashes.txt 2>/dev/null || true
if [ ! -f out/verdict.txt ]; then
  if [ -s out/crashes.txt ]; then echo "FAIL crash (see crashes.txt)" > out/verdict.txt; else echo "PASS no crash" > out/verdict.txt; fi
fi
cat out/verdict.txt; cat out/crashes.txt | head -40
exit 0
