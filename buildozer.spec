[app]
title = AXIOM
package.name = axiom_hunter
package.domain = com.anth
source.dir = .
source.include_exts = py,png,jpg,json,txt
version = 24.7

# نسخه‌ی cryptography رو به 3.4.8 پین کردیم (سازگار با p4a و OpenSSL)
# openssl و pycryptodome رو حذف کردیم تا تداخل نداشته باشن
requirements = python3,kivy==2.3.0,requests,urllib3,chardet,idna,aiohttp,base58,mnemonic,pynacl==1.5.0,cryptography==3.4.8,colorama,psutil,plyer

orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE,VIBRATE,POST_NOTIFICATIONS,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.ndk = 23b
android.ndk_api = 21
android.build_tools = 34.0.0
android.accept_sdk_license = True
android.sdk_path = /opt/android-sdk
android.archs = arm64-v8a
android.allow_backup = True
android.presplash_color = #0f1117

# تنظیمات p4a برای کامپایل cryptography
p4a.branch = develop
p4a.fork = kivy
p4a.extra_build_args = --openssl

[buildozer]
log_level = 2
warn_on_root = 0
