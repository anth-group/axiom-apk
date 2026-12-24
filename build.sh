#!/bin/bash
set -e

export BUILDOZER_WARN_ON_ROOT=0
export ANDROID_HOME=/opt/android-sdk
export ANDROID_SDK_ROOT=/opt/android-sdk
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH=$JAVA_HOME/bin:$PATH

sudo rm -rf /usr/share/dotnet /opt/ghc 2>/dev/null || true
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
yes | $SDK_ROOT/tools/bin/sdkmanager --sdk_root=$SDK_ROOT "platform-tools" "platforms;android-33" "build-tools;33.0.2" "build-tools;34.0.0" > /dev/null 2>&1 || true

rm -rf .buildozer bin
rm -rf ~/.buildozer/android/platform/build
rm -rf ~/.gradle

set +e
buildozer android debug 2>&1 | tee buildozer.log
EXIT_CODE=${PIPESTATUS[0]}
set -e

if [ $EXIT_CODE -ne 0 ] || [ ! -f bin/*.apk ]; then
  echo "===== GRADLE / JAVA DEBUG ====="
  java -version 2>&1 || true
  echo "ANDROID_HOME=$ANDROID_HOME"
  ls -la $SDK_ROOT/platforms 2>/dev/null || true
  ls -la $SDK_ROOT/build-tools 2>/dev/null || true

  echo "===== GRADLEW STACKTRACE ====="
  DIST_DIR=$(find .buildozer/android/platform -type d -name "axiom_hunter" | head -n 1)
  if [ -n "$DIST_DIR" ] && [ -f "$DIST_DIR/gradlew" ]; then
    echo "Dist dir: $DIST_DIR"
    cat "$DIST_DIR/local.properties" 2>/dev/null || true
    (cd "$DIST_DIR" && ./gradlew assembleDebug --stacktrace) 2>&1 | tail -n 120 || true
  fi
  exit 1
fi
