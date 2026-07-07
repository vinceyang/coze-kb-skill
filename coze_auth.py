"""Coze OAuth JWT client: sign JWT with RS256, exchange for access_token, cache."""
import os
import time
import secrets
import base64
import json
import httpx
from pathlib import Path
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding


from dotenv import dotenv_values


def _load_env():
    env_path = Path(__file__).parent / ".env"
    if not env_path.exists():
        return
    for k, v in dotenv_values(env_path).items():
        if v is not None:
            os.environ.setdefault(k, v)


_load_env()


_cache = {"token": None, "expires_at": 0.0}


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _normalize_pem(pem: str) -> str:
    return pem.replace("\\n", "\n") if "\\n" in pem else pem


def _sign_jwt() -> str:
    private_key = serialization.load_pem_private_key(
        _normalize_pem(os.environ["COZE_OAUTH_PRIVATE_KEY"]).encode("utf-8"),
        password=None,
    )
    now = int(time.time())
    header = {"alg": "RS256", "typ": "JWT", "kid": os.environ["COZE_OAUTH_PUBLIC_KEY_ID"]}
    payload = {
        "iss": os.environ["COZE_OAUTH_CLIENT_ID"],
        "aud": os.environ.get("COZE_OAUTH_AUD", "api.coze.cn"),
        "iat": now,
        "exp": now + 3600,
        "jti": secrets.token_hex(16),
    }
    signing_input = (
        _b64url(json.dumps(header, separators=(",", ":")).encode())
        + "."
        + _b64url(json.dumps(payload, separators=(",", ":")).encode())
    ).encode()
    signature = private_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    return signing_input.decode() + "." + _b64url(signature)


def get_access_token(force_refresh: bool = False) -> str:
    now = time.time()
    if not force_refresh and _cache["token"] and _cache["expires_at"] > now + 60:
        return _cache["token"]
    jwt_token = _sign_jwt()
    api_base = os.environ.get("COZE_API_BASE", "https://api.coze.cn")
    r = httpx.post(
        f"{api_base}/api/permission/oauth2/token",
        headers={"Authorization": f"Bearer {jwt_token}", "Content-Type": "application/json"},
        json={"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "duration_seconds": 900},
        timeout=30,
    )
    r.raise_for_status()
    data = r.json()
    _cache["token"] = data["access_token"]
    _cache["expires_at"] = now + int(data.get("expires_in", 900)) - 60
    return _cache["token"]


if __name__ == "__main__":
    print("signed JWT len:", len(_sign_jwt()))
    print("access_token:", get_access_token()[:20] + "...")