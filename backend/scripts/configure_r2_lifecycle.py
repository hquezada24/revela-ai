"""
Apply the image retention rules (app/core/retention.py) to the R2 bucket.

    cd backend && venv/bin/python -m scripts.configure_r2_lifecycle          # dry run
    cd backend && venv/bin/python -m scripts.configure_r2_lifecycle --apply

Needs R2_* in .env with an API token allowed to edit the bucket's settings
(Admin Read & Write). Idempotent: re-run it after changing the retention.
PutBucketLifecycleConfiguration replaces every rule of the bucket, so rules
this script does not manage (e.g. R2's default multipart-abort rule) are
read first and kept. R2 removes expired objects within ~24h of expiry.
"""

import argparse
import json

from botocore.exceptions import ClientError
from dotenv import load_dotenv

from app.core.retention import (
    GENERATED_PREFIX,
    GENERATED_RETENTION_DAYS,
    UPLOAD_PREFIX,
    UPLOAD_RETENTION_DAYS,
)
from app.services.r2_storage_service import R2StorageService

RULE_ID_PREFIX = "revela-retention-"


def retention_rules() -> list[dict]:
    return [
        {
            "ID": f"{RULE_ID_PREFIX}uploads",
            "Filter": {"Prefix": UPLOAD_PREFIX},
            "Status": "Enabled",
            "Expiration": {"Days": UPLOAD_RETENTION_DAYS},
        },
        {
            "ID": f"{RULE_ID_PREFIX}generated",
            "Filter": {"Prefix": GENERATED_PREFIX},
            "Status": "Enabled",
            "Expiration": {"Days": GENERATED_RETENTION_DAYS},
        },
    ]


def current_rules(storage: R2StorageService) -> list[dict]:
    try:
        response = storage.client.get_bucket_lifecycle_configuration(Bucket=storage.bucket_name)
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "NoSuchLifecycleConfiguration":
            return []
        raise
    return response.get("Rules", [])


def merged_rules(existing: list[dict]) -> list[dict]:
    """Our rules replace their previous versions; every other rule is kept."""
    others = [r for r in existing if not r.get("ID", "").startswith(RULE_ID_PREFIX)]
    return others + retention_rules()


def configure(storage: R2StorageService, apply: bool) -> list[dict]:
    rules = merged_rules(current_rules(storage))
    if apply:
        storage.client.put_bucket_lifecycle_configuration(
            Bucket=storage.bucket_name,
            LifecycleConfiguration={"Rules": rules},
        )
    return rules


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--apply", action="store_true", help="write the rules (default: dry run)")
    args = parser.parse_args()

    load_dotenv()
    storage = R2StorageService()
    rules = configure(storage, apply=args.apply)
    print(json.dumps(rules, indent=2))
    if args.apply:
        print(f"✅ Lifecycle rules written to bucket '{storage.bucket_name}'")
    else:
        print("Dry run: nothing written. Re-run with --apply.")


if __name__ == "__main__":
    main()
