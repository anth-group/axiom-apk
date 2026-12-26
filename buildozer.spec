[app]
title = Axiom wallet monster
package.name = axiom_hunter
package.domain = com.anth
source.dir = .
source.include_exts = py,png,jpg,json,txt
version = 24.7

requirements = python3,kivy==2.2.1,requests,urllib3,chardet,idna,base58,mnemonic,colorama,pycryptodome,ecdsa

orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE,VIBRATE,POST_NOTIFICATIONS,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE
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
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/icon.png

p4a.branch = v2024.01.21
p4a.fork = kivy

[buildozer]
log_level = 2
warn_on_root = 0
