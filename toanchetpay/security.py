import hashlib
import hmac


class HashGenerator:
    def __init__(self, secret_key: str):
        self._secret_key = secret_key.encode("utf-8")

    def generate(self, message: str) -> str:
        return hmac.new(self._secret_key, message.encode("utf-8"), hashlib.sha512).hexdigest().upper()

    def for_session(self, merchant_id: str, login_id: str, password: str, txid: str) -> str:
        return self.generate(merchant_id + login_id + password + txid)

    def for_status(self, merchant_id: str, login_id: str, password: str, payment_token_id: str) -> str:
        return self.generate(merchant_id + login_id + password + payment_token_id)
