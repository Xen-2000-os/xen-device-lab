#!/usr/bin/env python3
"""Step runner. steps.json = list of objects, one action each:
  {"tap":[x,y]} {"tap_text":"Next"} {"tap_id":"com.x:id/btn"} {"long_press":[x,y]}
  {"swipe":[x1,y1,x2,y2,ms]} {"type":"hello"} {"key":"ENTER"|66} {"back":true}
  {"home":true} {"wait":2} {"screenshot":"name"} {"launch":true} {"shell":"am start ..."}
After every step: screenshot + uiautomator XML dump (out/shots/NN-*.png/.xml)."""
import json, re, subprocess, sys, time, os, xml.etree.ElementTree as ET
steps_file, out = sys.argv[1], sys.argv[2]
shots = os.path.join(out, "shots"); os.makedirs(shots, exist_ok=True)
pkg = os.environ.get("PKG", "")
def sh(*a, cap=False):
    r = subprocess.run(["adb", *a], capture_output=True, text=not cap)
    return r.stdout
def snap(n, name):
    base = os.path.join(shots, f"{n:02d}-{name}")
    with open(base + ".png", "wb") as f:
        f.write(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True).stdout)
    sh("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    x = sh("shell", "cat", "/sdcard/ui.xml")
    with open(base + ".xml", "w") as f: f.write(x or "")
    return x or ""
def find(xml, attr, val):
    try: root = ET.fromstring(xml)
    except Exception: return None
    for nd in root.iter("node"):
        v = nd.get(attr, "")
        if v == val or (attr in ("text", "content-desc") and val.lower() in v.lower()):
            m = re.findall(r"\d+", nd.get("bounds", ""))
            if len(m) == 4:
                a, b, c, d = map(int, m); return ((a + c) // 2, (b + d) // 2)
    return None
try: steps = json.load(open(steps_file))
except Exception as e: print("bad steps json:", e); steps = []
xml = snap(0, "launch")
for i, st in enumerate(steps, 1):
    (k, v), = list(st.items())[:1] or [(None, None)]
    try:
        if k == "tap": sh("shell", "input", "tap", str(v[0]), str(v[1]))
        elif k == "long_press": sh("shell", "input", "swipe", str(v[0]), str(v[1]), str(v[0]), str(v[1]), "800")
        elif k in ("tap_text", "tap_id"):
            p = find(xml, "text", v) or find(xml, "content-desc", v) if k == "tap_text" else find(xml, "resource-id", v)
            if not p:
                time.sleep(2); xml = snap(i, "retry")
                p = (find(xml, "text", v) or find(xml, "content-desc", v)) if k == "tap_text" else find(xml, "resource-id", v)
            if p: sh("shell", "input", "tap", str(p[0]), str(p[1]))
            else: print(f"step {i}: {k} '{v}' not found")
        elif k == "swipe": sh("shell", "input", "swipe", *[str(x) for x in v])
        elif k == "type": sh("shell", "input", "text", str(v).replace(" ", "%s"))
        elif k == "key": sh("shell", "input", "keyevent", str(v) if str(v).isdigit() else "KEYCODE_" + str(v).upper())
        elif k == "back": sh("shell", "input", "keyevent", "KEYCODE_BACK")
        elif k == "home": sh("shell", "input", "keyevent", "KEYCODE_HOME")
        elif k == "wait": time.sleep(float(v))
        elif k == "launch": sh("shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1")
        elif k == "shell": sh("shell", *str(v).split())
        elif k == "shell_raw": sh("shell", str(v))  # one string, run by the device shell (allows ; and quotes)
        elif k == "screenshot": pass
        else: print(f"step {i}: unknown action {k}")
    except Exception as e: print(f"step {i} error: {e}")
    time.sleep(1.5)
    name = re.sub(r"[^A-Za-z0-9]+", "_", f"{k}_{v}")[:40]
    xml = snap(i, name)
    print(f"step {i}: {k} {v} -> shot {i:02d}")
# visible texts summary of final screen
try:
    root = ET.fromstring(xml)
    t = [n.get("text") or n.get("content-desc") for n in root.iter("node") if (n.get("text") or n.get("content-desc"))]
    open(os.path.join(out, "final_texts.txt"), "w").write("\n".join(t))
except Exception: pass
