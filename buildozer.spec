[app]
title = AXIOM
package.name = axiom_hunter
package.domain = com.anth
source.dir = .
source.include_exts = py,png,jpg,json,txt
version = 24.7

# 锁定 Python 3.11.5 和 Kivy 2.3.0，这是经过验证的稳定组合
requirements = python3,kivy==2.3.0,requests,urllib3,chardet,idna,aiohttp,base58,mnemonic,pycryptodomex,colorama,psutil,plyer

orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE,VIBRATE,POST_NOTIFICATIONS,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.build_tools = 34.0.0
android.accept_sdk_license = True
android.sdk_path = /opt/android-sdk
# 同时支持 64 位和 32 位，避免在部分手机上无法安装
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.presplash_color = #0f1117
android.skip_update = True

# 关键：锁定 python-for-android 到已知稳定的版本
p4a.branch = v2024.01.21
p4a.fork = kivy

[buildozer]
log_level = 2
warn_on_root = 0
