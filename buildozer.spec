[app]
title = AXIOM
package.name = axiom_hunter
package.domain = com.anth
source.dir = .
source.include_exts = py,png,jpg,json,txt
version = 24.7
requirements = python3,kivy==2.3.0,requests,urllib3,chardet,idna,aiohttp,base58,mnemonic,pycryptodome,pynacl,cryptography,colorama,psutil,openssl,libffi,libsodium,plyer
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
android.archs = arm64-v8a
android.allow_backup = True
android.presplash_color = #0f1117
p4a.branch = release
p4a.fork = kivy

[buildozer]
log_level = 2
warn_on_root = 0
