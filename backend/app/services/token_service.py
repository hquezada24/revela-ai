from fastapi import HTTPException, status
from sqlalchemy import update
from sqlmodel import Session, select

from app.models.token_transactions import TokenTransaction, TokenTransactionReason
from app.models.users import User
from app.schemas.generation_jobs import InputData, Quality

TOKENS_PER_IMAGE = {
    Quality.STANDARD: 1,
    Quality.HD: 2,
}


# Tokens every new account starts with: one generation of three standard
# portraits, or one HD and one standard. Kept small because sign-up does not
# verify the email, so each extra token is also a gift to fake accounts.
# The pricing page shows this number too (frontend/lib/pricing.ts).
SIGNUP_FREE_TOKENS = 3


def grant_signup_tokens(db: Session, user: User) -> None:
    """Give a new user their free tokens and record the grant.

    The user must already be flushed (so it has an id). Does not commit: the
    caller commits it together with the new user, so an account never exists
    without its grant.
    """
    user.token_balance += SIGNUP_FREE_TOKENS
    db.add(
        TokenTransaction(
            user_id=user.id,
            amount=SIGNUP_FREE_TOKENS,
            reason=TokenTransactionReason.SIGNUP_GRANT,
            balance_after=user.token_balance,
        )
    )


def grant_tokens(
    db: Session,
    user_id: int,
    amount: int,
    reason: TokenTransactionReason = TokenTransactionReason.ADMIN_GRANT,
) -> int:
    """Add tokens to a user's balance and record why.

    Does not commit. Returns the new balance; raises 404 if there is no
    such user.
    """
    if amount <= 0:
        raise ValueError("amount must be positive")
    # In one UPDATE, like spend_tokens, so a generation charged at the same
    # time is not lost
    new_balance = db.execute(
        update(User)
        .where(User.id == user_id)
        .values(token_balance=User.token_balance + amount)
        .returning(User.token_balance)
    ).scalar_one_or_none()
    if new_balance is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    db.add(
        TokenTransaction(
            user_id=user_id,
            amount=amount,
            reason=reason,
            balance_after=new_balance,
        )
    )
    return new_balance


def generation_cost(input_data: InputData) -> int:
    """Tokens needed for a generation: per-image cost times the image count."""
    return TOKENS_PER_IMAGE[input_data.quality] * input_data.count


def spend_tokens(db: Session, user_id: int, amount: int, job_id: int) -> int:
    """Deduct tokens for a job and record the transaction.

    Does not commit: the caller commits it together with the job, so the job
    and the charge are saved together or not at all.

    Returns the user's new balance. Raises 402 if the balance is too low.
    """
    # A single conditional UPDATE: the balance check and the deduction happen
    # in one statement, so two simultaneous requests cannot both spend the
    # same tokens and leave the balance negative.
    new_balance = db.execute(
        update(User)
        .where(User.id == user_id, User.token_balance >= amount)
        .values(token_balance=User.token_balance - amount)
        .returning(User.token_balance)
    ).scalar_one_or_none()

    if new_balance is None:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Not enough tokens: this generation costs {amount}.",
        )

    db.add(
        TokenTransaction(
            user_id=user_id,
            amount=-amount,
            reason=TokenTransactionReason.GENERATION,
            job_id=job_id,
            balance_after=new_balance,
        )
    )
    return new_balance


def refund_tokens(db: Session, job_id: int) -> int | None:
    """Give back the tokens charged for a job and record the refund.

    Safe to call more than once for the same job: it refunds only if the job
    has a charge and no refund yet. Jobs created before token charging have
    no charge, so nothing is refunded for them.

    The caller must hold a lock on the job row (SELECT ... FOR UPDATE), so
    two processes cannot refund the same job at the same time. Does not
    commit: the caller commits it together with the job's FAILED status.

    Returns the user's new balance, or None if nothing was refunded.
    """
    transactions = db.exec(
        select(TokenTransaction).where(TokenTransaction.job_id == job_id)
    ).all()

    charge = next(
        (t for t in transactions if t.reason == TokenTransactionReason.GENERATION),
        None,
    )
    already_refunded = any(
        t.reason == TokenTransactionReason.REFUND for t in transactions
    )
    if charge is None or already_refunded:
        return None

    amount = -charge.amount  # the charge is stored as a negative amount
    new_balance = db.execute(
        update(User)
        .where(User.id == charge.user_id)
        .values(token_balance=User.token_balance + amount)
        .returning(User.token_balance)
    ).scalar_one()

    db.add(
        TokenTransaction(
            user_id=charge.user_id,
            amount=amount,
            reason=TokenTransactionReason.REFUND,
            job_id=job_id,
            balance_after=new_balance,
        )
    )
    return new_balance
