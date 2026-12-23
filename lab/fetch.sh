#!/usr/bin/env bash
# fetch.sh <url-or-drive-id> <out>  — handles Google Drive share links and large-file confirm
set -euo pipefail
SRC="$1"; OUT="$2"
ID=""
if [[ "$SRC" =~ ^[A-Za-z0-9_-]{20,}$ ]]; then ID="$SRC"
elif [[ "$SRC" =~ /file/d/([A-Za-z0-9_-]+) ]]; then ID="${BASH_REMATCH[1]}"
elif [[ "$SRC" =~ [\?\&]id=([A-Za-z0-9_-]+) ]] && [[ "$SRC" == *google* ]]; then ID="${BASH_REMATCH[1]}"; fi
if [ -n "$ID" ]; then
  URL="https://drive.usercontent.google.com/download?id=${ID}&export=download&confirm=t"
else
  URL="$SRC"
fi
curl -fL --retry 3 -o "$OUT" "$URL"
# sanity: APK is a zip
if ! head -c 2 "$OUT" | grep -q PK; then
  echo "Downloaded file is not an APK (zip). First bytes:"; head -c 400 "$OUT"; exit 1
fi
ls -l "$OUT"
