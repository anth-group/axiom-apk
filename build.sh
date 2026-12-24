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
yes | $SDK_ROOT/tools/bin/sdkmanager --sdk_root=$SDK_ROOT "platform-tools" "platforms;android-33" "build-tools;33.0.2" "build-tools;34.0.0" > /dev/null 2>&1 || true

pip install --upgrade "cython==0.29.36" || true

cd /home/user/hostcwd
rm -rf .buildozer bin
rm -rf /root/.buildozer/android/platform/build

buildozer android debug
