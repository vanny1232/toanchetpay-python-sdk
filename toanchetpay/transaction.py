from dataclasses import dataclass, fields
from .exceptions import ValidationException


@dataclass
class ToanchetPayTransaction:
    txid: str
    purchase_amount: str
    purchase_currency: str
    purchase_date: str
    purchase_desc: str
    invoiceid: str
    item: str = "1"
    quantity: str = "1"
    expiry_time: str = "5"
    payment_card: str | None = None
    operation_type: str | None = None
    terminal_id: str | None = None
    counter_id: str | None = None
    opr_device: str | None = None
    call_back_url: str | None = None

    @classmethod
    def standard(cls, *args, **kwargs):
        return cls(*args, **kwargs)

    @classmethod
    def mpgs(cls, *args, **kwargs):
        return cls(*args, **kwargs).with_payment_card("1")

    @classmethod
    def khqr(cls, *args, **kwargs):
        """Open a bank-hosted KHQR webview session."""
        return cls(*args, **kwargs).with_operation_type("3")

    @classmethod
    def khqr_string(cls, *args, **kwargs):
        """Request a QR payload to render on the merchant's page."""
        return cls(*args, **kwargs).with_operation_type("5")

    @classmethod
    def khqr_pos(cls, txid, purchase_amount, purchase_currency, purchase_date,
                 purchase_desc, invoiceid, terminal_id, counter_id,
                 item="1", quantity="1", expiry_time="5"):
        if not terminal_id or not counter_id:
            raise ValidationException("KHQR POS requires terminal_id and counter_id.")
        return cls.khqr_string(txid, purchase_amount, purchase_currency, purchase_date, purchase_desc,
                               invoiceid, item, quantity, expiry_time).with_terminal(terminal_id, counter_id)

    @classmethod
    def deeplink(cls, txid, purchase_amount, purchase_currency, purchase_date,
                 purchase_desc, invoiceid, opr_device, call_back_url,
                 item="1", quantity="1", expiry_time="5"):
        return cls(txid, purchase_amount, purchase_currency, purchase_date, purchase_desc,
                   invoiceid, item, quantity, expiry_time).with_deeplink(opr_device, call_back_url)

    def with_payment_card(self, payment_card: str):
        self.payment_card = payment_card
        return self

    def with_operation_type(self, operation_type: str):
        self.operation_type = operation_type
        return self

    def with_terminal(self, terminal_id: str, counter_id: str):
        self.terminal_id, self.counter_id = terminal_id, counter_id
        return self

    def with_deeplink(self, opr_device: str, call_back_url: str):
        self.opr_device, self.call_back_url = opr_device, call_back_url
        return self

    def to_dict(self) -> dict[str, str]:
        for name in ("txid", "purchase_amount", "purchase_currency", "purchase_date", "purchase_desc", "invoiceid"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValidationException(f"ToanchetPayTransaction: '{name}' must be a nonempty string.")
        terminal_configured = self.terminal_id is not None or self.counter_id is not None
        if self.operation_type == "5" and terminal_configured and (not self.terminal_id or not self.counter_id):
            raise ValidationException("KHQR POS requires terminal_id and counter_id.")
        names = {"purchase_amount": "purchaseAmount", "purchase_currency": "purchaseCurrency",
                 "purchase_date": "purchaseDate", "purchase_desc": "purchaseDesc",
                 "expiry_time": "expiryTime", "payment_card": "paymentCard",
                 "operation_type": "operationType", "terminal_id": "terminalId",
                 "counter_id": "counterId", "opr_device": "oprDevice", "call_back_url": "callBackUrl"}
        return {names.get(f.name, f.name): str(getattr(self, f.name))
                for f in fields(self) if getattr(self, f.name) is not None}
