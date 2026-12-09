#!/usr/bin/env bash
# Builds the Android APK of Heat Seeker on Linux or macOS. The finished APK ends up in
# Application/build/apk/. Extra options are passed to flet, e.g.
#   scripts/build_apk.sh --arch arm64-v8a    (smaller, 64-bit phones only)
# The first build downloads Flutter, Java and the Android SDK (8-10 GB) into your home folder.
set -euo pipefail

PROJECT="$(cd "$(dirname "$0")/.." && pwd)"

if ! command -v git >/dev/null; then
    echo "Flutter needs git. Install it first, e.g. on Ubuntu or Zorin:  sudo apt install git" >&2
    exit 1
fi
if grep -q "^TESTING = True" "$PROJECT/Application/Testing.py"; then
    echo "Testing.py has TESTING = True: the APK would show made-up data. Set it to False first." >&2
    exit 1
fi

cd "$PROJECT/Application"
exec "$PROJECT/env/bin/flet" build apk --yes "$@"
