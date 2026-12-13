"""Atlas sealed-release change authorization.

A salted scrypt digest authenticates a human release authorization secret. A
secp256k1 ECDSA signature binds the release manifests and security policy.
Only public verification material is stored; no password or private scalar is
persisted. Scientific evidence is kept in the independent mutable state tree.

This makes unauthorized release changes DETECTABLE, not impossible for someone
who can replace the entire local program or brute-force a short PIN offline.
"""
from __future__ import annotations

import base64
import getpass
import hashlib
import hmac
import json
import secrets
import sys
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

POLICY_FILENAME = 'CHANGE_AUTHORITY.json'
SIGNATURE_FILENAME = 'RELEASE_AUTHORIZATION.json'
KDF_N = 1 << 16
KDF_R = 8
KDF_P = 1
# Group order of the secp256k1 elliptic curve, not a hash algorithm.
SECP256K1_ORDER = int(
    'FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141', 16
)


def _file_hash(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':')).encode('utf-8')


def _key_material(password: str, policy: dict[str, Any]) -> bytes:
    if (policy.get('kdf') != 'scrypt' or policy.get('n') != KDF_N
            or policy.get('r') != KDF_R or policy.get('p') != KDF_P):
        raise ValueError('unrecognized change-authority KDF')
    return hashlib.scrypt(password.encode('utf-8'),
                          salt=bytes.fromhex(policy['salt_hex']), n=KDF_N,
                          r=KDF_R, p=KDF_P, dklen=32, maxmem=128 * 1024 * 1024)


def _private_key(kdf_output: bytes) -> ec.EllipticCurvePrivateKey:
    # Domain-separated, valid scalar; the scrypt output is not stored.
    scalar_hash = hashlib.sha256(b'ATLAS/RELEASE/SECP256K1/V1\0' + kdf_output).digest()
    scalar = (int.from_bytes(scalar_hash, 'big') % (SECP256K1_ORDER - 1)) + 1
    return ec.derive_private_key(scalar, ec.SECP256K1())


def _password_verifier(kdf_output: bytes) -> str:
    return hashlib.sha256(b'ATLAS/PASSWORD-VERIFY/V1\0' + kdf_output).hexdigest()


def initialize_policy(root: str | Path, password: str) -> dict[str, Any]:
    """Initialize ONCE, prior to first authorized reseal. Requires a trusted base."""
    root = Path(root).resolve()
    path = root / POLICY_FILENAME
    if path.exists() or (root / SIGNATURE_FILENAME).exists():
        raise FileExistsError('release change authority is already configured')
    if not password:
        raise ValueError('nonempty release authorization secret required')
    template: dict[str, Any] = {
        'schema': 'atlas-release-change-authority/v1',
        'kdf': 'scrypt', 'n': KDF_N, 'r': KDF_R, 'p': KDF_P,
        'salt_hex': secrets.token_hex(16),
        'signature_algorithm': 'ECDSA-secp256k1-SHA256',
        'scope': 'SEALED_RUNTIME_AND_DOCUMENTATION',
        'scientific_working_memory': 'EXTERNAL_MUTABLE_NOT_RELEASE_EDIT',
    }
    kdf_output = _key_material(password, template)
    template['password_hash'] = _password_verifier(kdf_output)
    public_key = _private_key(kdf_output).public_key()
    template['public_key_compressed_hex'] = public_key.public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.CompressedPoint
    ).hex()
    path.write_text(json.dumps(template, ensure_ascii=False, sort_keys=True,
                               indent=2) + '\n', encoding='utf-8')
    return {'status': 'CHANGE_AUTHORITY_INITIALIZED', 'policy': POLICY_FILENAME,
            'password_or_private_key_written': False}


def authenticate(root: str | Path, password: str) -> ec.EllipticCurvePrivateKey:
    root = Path(root).resolve()
    policy = json.loads((root / POLICY_FILENAME).read_text(encoding='utf-8'))
    kdf_output = _key_material(password, policy)
    if not hmac.compare_digest(_password_verifier(kdf_output), policy['password_hash']):
        raise PermissionError('release change authorization refused')
    private_key = _private_key(kdf_output)
    public_hex = private_key.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.CompressedPoint
    ).hex()
    if not hmac.compare_digest(public_hex, policy['public_key_compressed_hex']):
        raise PermissionError('release authority public verifier mismatch')
    return private_key


def _signed_subject(root: Path) -> dict[str, str]:
    return {
        'schema': 'atlas-sealed-release-signature-subject/v1',
        'release_manifest_sha256': _file_hash(root / 'RELEASE_MANIFEST.json'),
        'distribution_manifest_sha256': _file_hash(root / 'DISTRIBUTION_MANIFEST.json'),
        'file_tree_sha256': _file_hash(root / 'FILE_TREE.md'),
        'change_authority_sha256': _file_hash(root / POLICY_FILENAME),
    }


def sign_release(root: str | Path, private_key: ec.EllipticCurvePrivateKey) -> dict[str, Any]:
    root = Path(root).resolve()
    subject = _signed_subject(root)
    signature = private_key.sign(_canonical_bytes(subject), ec.ECDSA(hashes.SHA256()))
    record = {
        'schema': 'atlas-secp256k1-release-authorization/v1',
        'subject': subject,
        'signature_base64': base64.b64encode(signature).decode('ascii'),
        'algorithm': 'ECDSA-secp256k1-SHA256',
    }
    (root / SIGNATURE_FILENAME).write_text(
        json.dumps(record, sort_keys=True, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    return {'status': 'RELEASE_AUTHORIZED', 'signature_file': SIGNATURE_FILENAME}


def verify_release(root: str | Path, *, verify_contents: bool = True) -> dict[str, Any]:
    """Check public signature and optionally the complete controlled file tree."""
    root = Path(root).resolve()
    try:
        policy = json.loads((root / POLICY_FILENAME).read_text(encoding='utf-8'))
        signed = json.loads((root / SIGNATURE_FILENAME).read_text(encoding='utf-8'))
        if (policy['signature_algorithm'] != 'ECDSA-secp256k1-SHA256'
                or signed['algorithm'] != policy['signature_algorithm']):
            raise ValueError('signature algorithm mismatch')
        subject = _signed_subject(root)
        if subject != signed['subject']:
            raise ValueError('release signed subject differs from current manifests')
        public = ec.EllipticCurvePublicKey.from_encoded_point(
            ec.SECP256K1(), bytes.fromhex(policy['public_key_compressed_hex']))
        public.verify(base64.b64decode(signed['signature_base64'], validate=True),
                      _canonical_bytes(subject), ec.ECDSA(hashes.SHA256()))
        if verify_contents:
            release = json.loads((root / 'RELEASE_MANIFEST.json').read_text(encoding='utf-8'))
            for row in release['controlled_files']:
                path = root / row['path']
                if (not path.is_file() or path.stat().st_size != row['size']
                        or _file_hash(path) != row['sha256']):
                    raise ValueError('controlled release contents modified: ' + row['path'])
            distribution = json.loads((root / 'DISTRIBUTION_MANIFEST.json').read_text(encoding='utf-8'))
            for row in distribution['payload_files']:
                path = root / row['path']
                if (not path.is_file() or path.stat().st_size != row['size_bytes']
                        or _file_hash(path) != row['sha256']):
                    raise ValueError('distribution contents modified: ' + row['path'])
        return {'status': 'PASS_SIGNED_RELEASE', 'signature_valid': True,
                'controlled_contents_valid': bool(verify_contents)}
    except (OSError, KeyError, ValueError, TypeError, InvalidSignature) as exc:
        return {'status': 'FAIL_SIGNED_RELEASE', 'signature_valid': False,
                'reason': f'{type(exc).__name__}: {exc}'}


def prompt_secret(prompt: str = 'Atlas release change password: ') -> str:
    return getpass.getpass(prompt)


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description='Verify or initialize secured Atlas release')
    parser.add_argument('command', choices=('verify', 'init', 'authorize'))
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--password-stdin', action='store_true',
                        help='Read release password from stdin, never from command-line args')
    args = parser.parse_args()
    if args.command == 'verify':
        result = verify_release(args.root)
    else:
        password = sys.stdin.readline().rstrip('\n') if args.password_stdin else prompt_secret()
        if args.command == 'init':
            result = initialize_policy(args.root, password)
        else:
            from evaluation.build_release_controls import run
            result = run(args.root, password=password)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result['status'].startswith('FAIL'):
        raise SystemExit(2)


if __name__ == '__main__':
    main()
