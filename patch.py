import glob, os

# پیدا کردن پوشه python-for-android
candidates = glob.glob(os.path.expanduser("~/.buildozer/android/platform/*/python-for-android"))
candidates += glob.glob("/home/user/hostcwd/.buildozer/android/platform/*/python-for-android")
candidates += glob.glob("/root/.buildozer/android/platform/*/python-for-android")

patched = 0
for p4a in candidates:
    target = os.path.join(p4a, "pythonforandroid/recipes/libthorvg/__init__.py")
    if not os.path.isfile(target):
        continue
    try:
        s = open(target).read()
    except Exception:
        continue
    old = "clang_lib_dir = glob(pattern)[0]"
    new = "matches = glob(pattern); clang_lib_dir = matches[0] if matches else '/usr/lib'"
    if old in s:
        s = s.replace(old, new)
        open(target, "w").write(s)
        patched += 1
        print("patched:", target)

print("total patched:", patched)
