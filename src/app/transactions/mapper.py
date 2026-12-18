from app.transactions.models import Transaction
from app.transactions.schemas import TransactionResponse


def to_response(tx: Transaction) -> TransactionResponse:
    account_id = None
    if tx.deposit:
        account_id = tx.deposit.account_id
    elif tx.withdrawal:
        account_id = tx.withdrawal.account_id

    return TransactionResponse(
        id=tx.id,
        type=tx.type,
        amount=tx.amount,
        date=tx.date,
        reason=tx.reason,
        account_id=account_id,
        source_account_id=tx.transfer.source_account_id if tx.transfer else None,
        destination_account_id=tx.transfer.destination_account_id if tx.transfer else None,
    )