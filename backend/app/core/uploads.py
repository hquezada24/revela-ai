# app/core/uploads.py
"""
Rules for photos users upload straight to R2 through a presigned URL.
The frontend mirrors them in frontend/schemas/portraits.schema.ts.
"""

import re

from app.core.retention import UPLOAD_PREFIX

# The extension of the stored key comes from here, never from the filename
UPLOAD_CONTENT_TYPES = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5MB


def user_upload_prefix(user_id: int) -> str:
    # Trailing slash: user 1 must not match the keys of user 12
    return f"{UPLOAD_PREFIX}{user_id}/"


def is_user_upload_key(user_id: int, object_key: str) -> bool:
    """
    True only for a key shaped exactly like the ones we issue to this user:
    uploads/{user_id}/YYYY/MM/DD/{uuid4}.{ext}. Matching the whole shape, not
    just the prefix, also rules out keys like uploads/1/../2/... .
    """
    extensions = "|".join(sorted(set(UPLOAD_CONTENT_TYPES.values())))
    pattern = (
        re.escape(user_upload_prefix(user_id))
        + r"\d{4}/\d{2}/\d{2}/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
        + rf"\.(?:{extensions})"
    )
    return re.fullmatch(pattern, object_key) is not None
