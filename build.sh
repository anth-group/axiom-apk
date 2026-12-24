#!/bin/bash
set -e
export BUILDOZER_WARN_ON_ROOT=0

# آزادسازی فضای دیسک رانر
sudo rm -rf /usr/share/dotnet /opt/ghc /usr/local/lib/android/sdk/ndk 2>/dev/null || true
sudo apt-get clean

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

rm -rf .buildozer bin
rm -rf ~/.buildozer/android/platform/build

# لاگ کامل رو ذخیره کن تا اگه شکست خورد، خطای واقعی رو ببینیم
buildozer android debug 2>&1 | tee buildozer.log || true

# آخرین خطای واقعی رو نشون بده
echo "===== LAST 60 LINES OF REAL ERROR ====="
grep -iE "error|failed|Traceback|Exception" buildozer.log | tail -n 60 || true
echo "===== END ====="

# ادامه: اگه APK ساخته نشد، خطا بده
if [ ! -f bin/*.apk ]; then
  echo "No APK produced — failing job"
  exit 1
fi
