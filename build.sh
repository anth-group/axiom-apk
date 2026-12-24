#!/bin/bash
set -e
export BUILDOZER_WARN_ON_ROOT=0

SDK_ROOT=/opt/android-sdk
mkdir -p $SDK_ROOT/cmdline-tools/latest

python3 -c "import urllib.request; urllib.request.urlretrieve('https://dl.google.com/android/repository/commandlinetools-linux-9477386_latest.zip', '/tmp/cmdline.zip')"
unzip -q /tmp/cmdline.zip -d /tmp/cmdline
mv /tmp/cmdline/cmdline-tools/* $SDK_ROOT/cmdline-tools/latest/
chmod +x $SDK_ROOT/cmdline-tools/latest/bin/sdkmanager

ln -sfn $SDK_ROOT/cmdline-tools/latest $SDK_ROOT/tools

yes | $SDK_ROOT/tools/bin/sdkmanager --sdk_root=$SDK_ROOT --licenses > /dev/null 2>&1 || true
yes | $SDK_ROOT/tools/bin/sdkmanager --sdk_root=$SDK_ROOT "platform-tools" "platforms;android-33" "build-tools;34.0.0" > /dev/null 2>&1 || true

pip install --upgrade "cython==0.29.36" || true

cd /home/user/hostcwd
rm -rf .buildozer bin
rm -rf /root/.buildozer/android/platform/build

# 1. اجرای اول برای دریافت سورس p4a
buildozer android debug || true

# 2. وصله خودکار باگ libthorvg
P4A_DIR=$(find /home/user/hostcwd/.buildozer/android/platform -maxdepth 2 -type d -name "python-for-android" | head -n 1)
if [ -n "$P4A_DIR" ] && [ -f "$P4A_DIR/pythonforandroid/recipes/libthorvg/__init__.py" ]; then
  python3 -c "
import os
p = os.path.join('$P4A_DIR', 'pythonforandroid/recipes/libthorvg/__init__.py')
s = open(p).read()
s = s.replace('clang_lib_dir = glob(pattern)[0]', 'matches = glob(pattern); clang_lib_dir = matches[0] if matches else \"/usr/lib\"')
open(p, 'w').write(s)
print('patched libthorvg')
"
fi

# 3. بیلد مجدد
rm -rf .buildozer/android/platform/build
buildozer android debug
