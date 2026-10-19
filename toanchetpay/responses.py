from dataclasses import dataclass, field
from typing import Any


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
        result = response.get("result") or response
        tx = result.get("xTran") or {}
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
        tx = response.get("xTran") or {}
        return cls(code=int(response.get("code", -1)),
                   error_details=str(response.get("errorDetails") or ""),
                   core_ref_num=str(response.get("coreRefNum") or ""),
                   txid=str(tx.get("txid") or ""), invoice_id=str(tx.get("invoiceid") or ""),
                   payment_token_id=str(tx.get("paymentTokenid") or ""),
                   purchase_amount=float(tx.get("purchaseAmount") or 0),
                   purchase_date=int(tx.get("purchaseDate") or 0),
                   confirm_date=int(tx.get("confirmDate") or 0), quantity=int(tx.get("quantity") or 0),
                   expiry_time=int(tx.get("expiryTime") or 0), purchase_type=int(tx.get("purchaseType") or 0),
                   save_token=int(tx.get("savetoken") or 0), tx_direction=int(response.get("TxDirection") or 0),
                   transaction_date=str(response.get("transactionDate") or ""),
                   masked_card=str(response.get("maskedCard") or ""), raw=response)

    def is_success(self) -> bool:
        return self.code == 0

    def is_confirmed(self) -> bool:
        return self.confirm_date > 0
