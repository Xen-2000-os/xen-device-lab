# xen-device-lab

Free Android test harness. Boots an Android emulator on GitHub Actions (ubuntu-latest, KVM, free on public repos), installs an APK, runs scripted taps, and uploads screenshots, UI dumps, a screen video, logcat and a crash verdict.

No XEN source lives here: APKs are downloaded at run time from a URL or a public Google Drive file id.

- Image: API 35 `google_apis` x86_64 (includes ARM translation, so arm64-only APKs run). Use `api=34` if the translator crashes.
- Trigger: Actions → device-run → Run workflow, or `gh workflow run run.yml -f apk_url=<id-or-url> -f steps='[...]'`.

## Steps JSON
One action per object, run in order. A screenshot and a uiautomator XML dump are saved after every step (`shots/NN-*.png|xml`), so the next run can tap by visible text.

```json
[{"wait":3},{"tap_text":"Get started"},{"swipe":[540,1600,540,400,300]},
 {"type":"hello"},{"key":"ENTER"},{"back":true},{"tap":[540,1200]},{"screenshot":"end"}]
```
Actions: `tap [x,y]`, `tap_text`, `tap_id`, `long_press [x,y]`, `swipe [x1,y1,x2,y2,ms]`, `type`, `key`, `back`, `home`, `wait s`, `launch`, `shell`, `screenshot`.

After the script, `monkey` random events (default 300) stress the app. The run fails on `FATAL EXCEPTION`, `Fatal signal` or an ANR in the package.

## Output (artifact `devlab-results`)
`verdict.txt`, `crashes.txt`, `shots/`, `video.mp4`, `logcat.txt`, `monkey.txt`, `steps.log`, `final_texts.txt`, `abilist.txt`.

MIT licensed.
