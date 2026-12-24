#!/bin/bash
set -e
export BUILDOZER_WARN_ON_ROOT=0

SDK_ROOT=/opt/android-sdk
sudo mkdir -p $SDK_ROOT/cmdline-tools/latest
sudo chown -R $USER:$USER $SDK_ROOT

python3 -c "import urllib.request; urllib.request.urlretrieve('https://dl.google.com/android/repository/commandlinetools-linux-9477386_latest.zip', '/tmp/cmdline.zip')"
unzip -q /tmp/cmdline.zip -d /tmp/cmdline
mv /tmp/cmdline/cmdline-tools/* $SDK_ROOT/cmdline-tools/latest/
chmod +x $SDK_ROOT/cmdline-tools/latest/bin/sdkmanager

ln -sfn $SDK_ROOT/cmdline-tools/latest $SDK_ROOT/tools

yes | $SDK_ROOT/tools/bin/sdkmanager --sdk_root=$SDK_ROOT --licenses > /dev/null 2>&1 || true
yes | $SDK_ROOT/tools/bin/sdkmanager --sdk_root=$SDK_ROOT "platform-tools" "platforms;android-33" "build-tools;34.0.0" > /dev/null 2>&1 || true

# 彻底清理缓存，确保全新构建
rm -rf .buildozer bin
rm -rf ~/.buildozer/android/platform/build

buildozer android debug || true

# 自动修复 libthorvg 的 IndexError（如果仍然出现）
P4A_DIR=$(find .buildozer/android/platform -maxdepth 2 -type d -name "python-for-android" | head -n 1)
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

rm -rf .buildozer/android/platform/build
buildozer android debug
