import base64
import io
from html import escape
from .exceptions import ValidationException, ToanchetPayException


class PaymentForm:
    def __init__(self, config):
        self.config = config

    def generate(self, session, tx_data, success_url, error_url, form_id="_toanchetpayForm") -> str:
        if not session.session_id or not session.payment_token_id:
            raise ValidationException("session_id and payment_token_id are required; call open_session first.")
        fields = {"merchantID": self.config.merchant_id, "sessionid": session.session_id,
                  "paymenttokenid": session.payment_token_id,
                  "description": tx_data.get("purchaseDesc", tx_data.get("description", "")),
                  "expirytime": tx_data.get("expiryTime", "5"),
                  "amount": tx_data.get("purchaseAmount", tx_data.get("amount", "")),
                  "quantity": tx_data.get("quantity", "1"), "item": tx_data.get("item", "1"),
                  "invoiceid": tx_data.get("invoiceid", tx_data.get("invoiceId", "")),
                  "currencytype": tx_data.get("purchaseCurrency", tx_data.get("currency", "USD")),
                  "transactionID": tx_data.get("txid", tx_data.get("transactionId", "")),
                  "paymentCard": tx_data.get("paymentCard", "0"),
                  "successUrlToReturn": success_url, "errorUrl": error_url}
        if tx_data.get("operationType") is not None:
            fields["operationType"] = tx_data["operationType"]
        hidden = "\n".join(f'<input type="hidden" name="{escape(k, quote=True)}" value="{escape(str(v), quote=True)}">'
                           for k, v in fields.items())
        # Locate the adjacent form without interpolating user input into JavaScript.
        return ('<!DOCTYPE html><html><head><meta charset="UTF-8"><title>Redirecting to payment...</title></head><body>'
                f'<form id="{escape(form_id, quote=True)}" action="{escape(self.config.get_payment_page_url(), quote=True)}" method="post">'
                + hidden + '<noscript><button type="submit">Click here to pay</button></noscript></form>'
                '<script>HTMLFormElement.prototype.submit.call(document.currentScript.previousElementSibling);</script></body></html>')

    def render(self, session, tx_data, success_url, error_url):
        print(self.generate(session, tx_data, success_url, error_url), end="")


class QrCodeGenerator:
    """PNG helper. Size and margin are pixels; QR modules retain integer scaling."""
    def __init__(self, size: int = 300, margin: int = 10):
        if size <= 0 or margin < 0 or 2 * margin >= size:
            raise ValidationException("Invalid QR size or margin.")
        self.size, self.margin = size, margin

    def to_png(self, qr_value: str) -> bytes:
        if not qr_value or not qr_value.strip():
            raise ValidationException("qr_value must not be empty; use khqr_string or khqr_pos.")
        try:
            import qrcode
            from PIL import Image
        except ImportError as exc:
            raise ToanchetPayException('Install QR support: pip install "toanchetpay-sdk[qr]"') from exc
        qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0, box_size=1)
        qr.add_data(qr_value)
        qr.make(fit=True)
        scale = (self.size - 2 * self.margin) // qr.modules_count
        if scale < 1:
            raise ValidationException("QR size is too small for this value.")
        image = qr.make_image(fill_color="black", back_color="white").convert("RGB")
        side = qr.modules_count * scale
        image = image.resize((side, side), Image.Resampling.NEAREST)
        canvas = Image.new("RGB", (self.size, self.size), "white")
        offset = (self.size - side) // 2
        canvas.paste(image, (offset, offset))
        output = io.BytesIO()
        canvas.save(output, format="PNG")
        return output.getvalue()

    def to_base64_data_uri(self, qr_value: str) -> str:
        return "data:image/png;base64," + base64.b64encode(self.to_png(qr_value)).decode("ascii")
