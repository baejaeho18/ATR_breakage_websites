"""Raw-payload store on the websec MinIO. Configured only through the environment:

ATR_MINIO_ENDPOINT (host:port), ATR_MINIO_ACCESS_KEY, ATR_MINIO_SECRET_KEY,
ATR_MINIO_BUCKET (default "atr-corpus"), ATR_MINIO_SECURE ("1" for TLS).
"""

from __future__ import annotations

import hashlib
import io
import json
from functools import lru_cache

from minio import Minio
from minio.error import S3Error

from .config import env


class RawStore:
    def __init__(self, client: Minio, bucket: str):
        self.client = client
        self.bucket = bucket
        if not client.bucket_exists(bucket):
            client.make_bucket(bucket)

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/json") -> str:
        self.client.put_object(self.bucket, key, io.BytesIO(data), len(data), content_type=content_type)
        return hashlib.sha256(data).hexdigest()

    def put_json(self, key: str, obj) -> str:
        return self.put_bytes(key, json.dumps(obj, ensure_ascii=False, sort_keys=True).encode())

    def get_bytes(self, key: str) -> bytes | None:
        try:
            resp = self.client.get_object(self.bucket, key)
        except S3Error as e:
            if e.code == "NoSuchKey":
                return None
            raise
        try:
            return resp.read()
        finally:
            resp.close()
            resp.release_conn()


@lru_cache(maxsize=1)
def raw_store() -> RawStore:
    client = Minio(
        env("ATR_MINIO_ENDPOINT", required=True),
        access_key=env("ATR_MINIO_ACCESS_KEY", required=True),
        secret_key=env("ATR_MINIO_SECRET_KEY", required=True),
        secure=env("ATR_MINIO_SECURE", "0") == "1",
    )
    return RawStore(client, env("ATR_MINIO_BUCKET", "atr-corpus") or "atr-corpus")
