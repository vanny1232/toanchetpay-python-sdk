from dataclasses import dataclass, field
from typing import Any
from .exceptions import HttpException


def _api_result(response):
    result = response.get("result", response)
    if not isinstance(result, dict):
        raise HttpException("Expected an object in the ACLEDA API result.")
    return result


def _api_code(result, default=None):
    code = result.get("code", default)
    if type(code) not in (int, str):
        raise HttpException("Expected an integer ACLEDA API code.")
    try:
        return int(code)
    except ValueError as exc:
        raise HttpException("Expected an integer ACLEDA API code.") from exc


def _api_transaction(result):
    tx = result.get("xTran")
    if tx is None:
        return {}
    if not isinstance(tx, dict):
        raise HttpException("Expected an object in the ACLEDA transaction response.")
    return tx


@dataclass
class OpenSessionResponse:
    session_id: str = ""
    payment_token_id: str = ""
    purchase_amount: float = 0.0
    purchase_date: int = 0
    quantity: int = 0
    expiry_time: int = 0
    fee_amount: float = 0.0
    tx_direction: int = 0
    qr_value: str | None = None
    deeplink_url: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_api_response(cls, response):
        result = _api_result(response)
        tx = _api_transaction(result)
        return cls(str(result.get("sessionid") or ""), str(tx.get("paymentTokenid") or ""),
                   float(tx.get("purchaseAmount") or 0), int(tx.get("purchaseDate") or 0),
                   int(tx.get("quantity") or 0), int(tx.get("expiryTime") or 0),
                   float(tx.get("feeAmount") or 0), int(result.get("TxDirection") or 0),
                   result.get("qrValue"), result.get("deeplinkUrl"), response)

    def has_qr_value(self) -> bool:
        return bool(self.qr_value)

    def has_deeplink_url(self) -> bool:
        return bool(self.deeplink_url)


@dataclass
class TransactionStatusResponse:
    code: int = -1
    error_details: str = ""
    core_ref_num: str = ""
    txid: str = ""
    invoice_id: str = ""
    payment_token_id: str = ""
    purchase_amount: float = 0.0
    purchase_date: int = 0
    confirm_date: int = 0
    quantity: int = 0
    expiry_time: int = 0
    purchase_type: int = 0
    save_token: int = 0
    tx_direction: int = 0
    transaction_date: str = ""
    masked_card: str = ""
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_api_response(cls, response):
        result = _api_result(response)
        tx = _api_transaction(result)
        return cls(code=_api_code(result, default=-1),
                   error_details=str(result.get("errorDetails") or ""),
                   core_ref_num=str(result.get("coreRefNum") or ""),
                   txid=str(tx.get("txid") or ""), invoice_id=str(tx.get("invoiceid") or ""),
                   payment_token_id=str(tx.get("paymentTokenid") or ""),
                   purchase_amount=float(tx.get("purchaseAmount") or 0),
                   purchase_date=int(tx.get("purchaseDate") or 0),
                   confirm_date=int(tx.get("confirmDate") or 0), quantity=int(tx.get("quantity") or 0),
                   expiry_time=int(tx.get("expiryTime") or 0), purchase_type=int(tx.get("purchaseType") or 0),
                   save_token=int(tx.get("savetoken") or 0), tx_direction=int(result.get("TxDirection") or 0),
                   transaction_date=str(result.get("transactionDate") or ""),
                   masked_card=str(result.get("maskedCard") or ""), raw=response)

    def is_success(self) -> bool:
        return self.code == 0

    def is_confirmed(self) -> bool:
        return self.confirm_date > 0
