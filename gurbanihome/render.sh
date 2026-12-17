#!/usr/bin/env bash
# Builds the Gurbani Home app for the iPhone simulator, runs its hidden render mode and
# copies the cards out. Usage: gurbanihome/render.sh <path-to-gurbaniHome-checkout> <out-dir> [all|quote|hukamnama] [yyyy-MM-dd] [nodate] [background-id]
set -euo pipefail

APP_REPO="$1"
OUT="$2"
WHAT="${3:-all}"
DAY="${4:-}"
NO_DATE="${5:-}"
BACKGROUND="${6:-}"
BUNDLE_ID="com.singh.GurbaniHome"
BUILD="$PWD/build/gurbanihome"

echo "Building Gurbani Home for the simulator"
xcodebuild -project "$APP_REPO/GurbaniHome.xcodeproj" -scheme GurbaniHome \
  -sdk iphonesimulator -configuration Release -derivedDataPath "$BUILD" \
  -destination 'generic/platform=iOS Simulator' \
  CODE_SIGNING_ALLOWED=NO build -quiet
APP=$(find "$BUILD/Build/Products" -maxdepth 2 -name 'GurbaniHome.app' -type d | head -1)
[ -n "$APP" ] || { echo "Built app not found"; exit 1; }

echo "Starting a simulator"
UDID=$(xcrun simctl list devices available -j | python3 -c '
import json,sys
devs=[d for rt,ds in json.load(sys.stdin)["devices"].items() if "iOS" in rt for d in ds if d["name"].startswith("iPhone")]
booted=[d for d in devs if d["state"]=="Booted"]
print((booted or devs)[-1]["udid"])')
xcrun simctl boot "$UDID" 2>/dev/null || true
xcrun simctl bootstatus "$UDID" -b

xcrun simctl install "$UDID" "$APP"
ARGS=(-renderCards "$WHAT")
[ -n "$DAY" ] && ARGS+=(-renderDate "$DAY")
[ "$NO_DATE" = nodate ] && ARGS+=(-renderNoDate)
[ -n "$BACKGROUND" ] && ARGS+=(-renderBackground "$BACKGROUND")
# A quote typed in by hand ("create your own quote"), as base64 Quote JSON.
[ -n "${RENDER_CUSTOM_QUOTE:-}" ] && ARGS+=(-renderCustomQuote "$RENDER_CUSTOM_QUOTE")
xcrun simctl launch --terminate-running-process "$UDID" "$BUNDLE_ID" "${ARGS[@]}"

DATA=$(xcrun simctl get_app_container "$UDID" "$BUNDLE_ID" data)
RENDER="$DATA/Documents/render"
echo "Waiting for the cards"
for _ in $(seq 1 180); do
  [ -f "$RENDER/done" ] && break
  sleep 1
done
[ -f "$RENDER/done" ] || { echo "Render mode did not finish in 3 minutes"; exit 1; }

mkdir -p "$OUT"
cp "$RENDER"/*.jpg "$RENDER/manifest.json" "$OUT"/ 2>/dev/null || cp "$RENDER/manifest.json" "$OUT"/
echo "Cards:"
ls -l "$OUT"
cat "$OUT/manifest.json"
