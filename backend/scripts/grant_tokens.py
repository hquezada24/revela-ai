"""Add tokens to an account by hand, recorded as an ADMIN_GRANT transaction.

    python -m scripts.grant_tokens user@example.com 20

Run from backend/, with DATABASE_URL pointing at the database to change.
"""

import argparse

from sqlmodel import Session

from app.db.database import engine
from app.services.token_service import grant_tokens
from app.services.user_service import get_user_by_email


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("email")
    parser.add_argument("amount", type=int)
    args = parser.parse_args()
    if args.amount <= 0:
        parser.error("amount must be positive")

    with Session(engine) as db:
        user = get_user_by_email(db, args.email)
        if user is None:
            parser.error(f"no account with email {args.email}")
        user_id, before = user.id, user.token_balance
        after = grant_tokens(db, user_id, args.amount)
        db.commit()
    print(f"user_id={user_id}: {before} -> {after} tokens (+{args.amount})")


if __name__ == "__main__":
    main()
