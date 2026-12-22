#!/usr/bin/env bash
# Usage: build.sh <directory containing the four guides> <output.apk>
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
sdk=${ANDROID_BUILD_DIR:-$HOME/ai/tools/android-build}
bt="$sdk/android-14"
jar="$sdk/android-34/android.jar"
export JAVA_HOME=$(ls -d "$sdk"/jdk-*)
export PATH="$JAVA_HOME/bin:$PATH"
out=$(realpath -m "$2")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work"/{assets,classes,dex}
python3 "$src/pack.py" "$1" "$work/assets"
cd "$work"
"$bt/aapt2" compile --dir "$src/res" -o res.zip
"$bt/aapt2" link -o base.apk -I "$jar" --manifest "$src/AndroidManifest.xml" -A assets -0 mp4 res.zip
javac -source 8 -target 8 -bootclasspath "$jar:$bt/core-lambda-stubs.jar" -d classes "$src"/*.java
(cd classes && zip -qr ../code.jar .)
"$bt/d8" --min-api 26 --lib "$jar" --output dex code.jar
(cd dex && zip -q ../base.apk classes.dex)
"$bt/zipalign" -f 4 base.apk aligned.apk
"$bt/apksigner" sign --ks "${KEYSTORE:-$HOME/ai/keys/skippy.keystore}" --ks-pass "file:${KEYSTORE_PASS_FILE:-$HOME/ai/keys/skippy-keystore.pass}" --out "$out" aligned.apk
