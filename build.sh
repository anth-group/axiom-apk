#!/bin/bash
set -e

export BUILDOZER_WARN_ON_ROOT=0
export ANDROID_HOME=/opt/android-sdk
export ANDROID_SDK_ROOT=/opt/android-sdk
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH=$JAVA_HOME/bin:$PATH

sudo rm -rf /usr/share/dotnet /opt/ghc 2>/dev/null || true
sudo apt-get clean

# --- ساخت شیم خالص پایتون برای cryptography (Ed25519 verification) ---
mkdir -p cryptography/hazmat/primitives/asymmetric

cat > cryptography/__init__.py <<'EOF'
__version__ = "42.0.0"
EOF

cat > cryptography/exceptions.py <<'EOF'
class InvalidSignature(Exception):
    pass
EOF

cat > cryptography/hazmat/__init__.py <<'EOF'
EOF

cat > cryptography/hazmat/primitives/__init__.py <<'EOF'
EOF

cat > cryptography/hazmat/primitives/asymmetric/__init__.py <<'EOF'
EOF

cat > cryptography/hazmat/primitives/asymmetric/ed25519.py <<'EOF'
import hashlib
from cryptography.exceptions import InvalidSignature

P = 2**255 - 19
L = 2**252 + 27742317777372353535851937790883648493
d = -121665 * pow(121666, P - 2, P) % P
I = pow(2, (P - 1) // 4, P)

def _xrecover(y):
    xx = (y * y - 1) * pow(d * y * y + 1, P - 2, P) % P
    x = pow(xx, (P + 3) // 8, P)
    if (x * x - xx) % P != 0:
        x = (x * I) % P
    if x % 2 != 0:
        x = P - x
    return x

_By = 4 * pow(5, P - 2, P) % P
_Bx = _xrecover(_By)
_B = (_Bx % P, _By % P, 1, (_Bx * _By) % P)

def _point_add(P1, P2):
    X1, Y1, Z1, T1 = P1
    X2, Y2, Z2, T2 = P2
    A = (Y1 - X1) * (Y2 - X2) % P
    B = (Y1 + X1) * (Y2 + X2) % P
    C = T1 * 2 * d * T2 % P
    D = Z1 * 2 * Z2 % P
    E = (B - A) % P
    F = (D - C) % P
    G = (D + C) % P
    H = (B + A) % P
    return ((E * F) % P, (G * H) % P, (F * G) % P, (E * H) % P)

def _point_mul(P1, e):
    Q = (0, 1, 1, 0)
    R = P1
    while e > 0:
        if e & 1:
            Q = _point_add(Q, R)
        R = _point_add(R, R)
        e >>= 1
    return Q

def _point_equal(P1, P2):
    X1, Y1, Z1, _ = P1
    X2, Y2, Z2, _ = P2
    return (X1 * Z2 - X2 * Z1) % P == 0 and (Y1 * Z2 - Y2 * Z1) % P == 0

def _decodepoint(s):
    if len(s) != 32:
        raise ValueError("bad point length")
    y = int.from_bytes(s, "little") & ((1 << 255) - 1)
    x = _xrecover(y)
    if (x & 1) != (s[31] >> 7):
        x = P - x
    pt = (x, y, 1, (x * y) % P)
    if (-x * x + y * y - 1 - d * x * x * y * y) % P != 0:
        raise ValueError("point not on curve")
    return pt

class Ed25519PublicKey:
    def __init__(self, pub_bytes):
        if len(pub_bytes) != 32:
            raise ValueError("Ed25519 public key must be 32 bytes")
        self._raw = bytes(pub_bytes)

    @classmethod
    def from_public_bytes(cls, data):
        return cls(data)

    def public_bytes_raw(self):
        return self._raw

    def verify(self, signature, data):
        sig = bytes(signature)
        msg = bytes(data)
        if len(sig) != 64:
            raise InvalidSignature("invalid signature length")
        try:
            A = _decodepoint(self._raw)
            R = _decodepoint(sig[:32])
        except Exception as exc:
            raise InvalidSignature(str(exc))
        S = int.from_bytes(sig[32:], "little")
        if S >= L:
            raise InvalidSignature("S out of range")
        h = int.from_bytes(hashlib.sha512(sig[:32] + self._raw + msg).digest(), "little") % L
        lhs = _point_mul(_B, S)
        rhs = _point_add(R, _point_mul(A, h))
        if not _point_equal(lhs, rhs):
            raise InvalidSignature("signature mismatch")
        return None
EOF
# --- پایان شیم ---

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
  echo "===== LAST 100 LINES ====="
  tail -n 100 buildozer.log
  echo "===== ERRORS ====="
  grep -n -i -E "error|failed|exception|traceback|cannot|fatal" buildozer.log | tail -n 80 || true
  exit 1
fi
