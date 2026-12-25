# coincurve.py — pure-Python shim روی ecdsa برای سازگاری با API coincurve
import hashlib, os, hmac
from ecdsa import SECP256k1, SigningKey, VerifyingKey, BadSignatureError
from ecdsa.util import sigencode_der, sigdecode_der

class PrivateKey:
    def __init__(self, secret=None):
        if secret is None:
            secret = os.urandom(32)
        if isinstance(secret, str):
            secret = bytes.fromhex(secret)
        self.secret = bytes(secret)
        self._sk = SigningKey.from_string(self.secret, curve=SECP256k1)

    @classmethod
    def from_hex(cls, hex_str):
        return cls(bytes.fromhex(hex_str))

    def to_hex(self):
        return self.secret.hex()

    @property
    def public_key(self):
        return PublicKey(self._sk.get_verifying_key())

    def sign(self, message, hasher=hashlib.sha256, custom_nonce=None):
        if isinstance(message, str):
            message = message.encode()
        digest = hasher(message).digest()
        return self._sk.sign_digest_deterministic(
            digest, hashfunc=hasher, sigencode=sigencode_der
        )

    def sign_recoverable(self, message, hasher=hashlib.sha256):
        # سازگاری: coincurve در بعضی جاها این را صدا می‌زند
        sig = self.sign(message, hasher=hasher)
        return sig + b"\x00"

class PublicKey:
    def __init__(self, data, verify=True):
        if isinstance(data, VerifyingKey):
            self._vk = data
            self._raw = data.to_string()
            return
        if isinstance(data, str):
            data = bytes.fromhex(data)
        if len(data) == 64:
            # uncompressed بدون prefix
            data = b"\x04" + data
        self._vk = VerifyingKey.from_string(data[1:] if data[0] in (2,3,4) and len(data) > 64 else data, curve=SECP256k1)
        self._raw = self._vk.to_string()

    @classmethod
    def from_secret(cls, secret):
        if isinstance(secret, str):
            secret = bytes.fromhex(secret)
        return PrivateKey(secret).public_key

    def format(self, compressed=True):
        if compressed:
            return self._vk.to_string("compressed")
        return b"\x04" + self._vk.to_string("uncompressed")

    def verify(self, signature, message, hasher=hashlib.sha256):
        if isinstance(message, str):
            message = message.encode()
        digest = hasher(message).digest()
        try:
            return self._vk.verify_digest(signature, digest, sigdecode=sigdecode_der)
        except BadSignatureError:
            return False

    def to_hex(self):
        return self._vk.to_string("compressed").hex()
