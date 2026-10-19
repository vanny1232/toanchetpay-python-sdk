from .config import ToanchetPayConfig
from .security import HashGenerator
from .http import HttpClient, HttpClientInterface
from .transaction import ToanchetPayTransaction
from .responses import OpenSessionResponse, TransactionStatusResponse
from .exceptions import ApiException


class ToanchetPayClient:
    def __init__(self, config: ToanchetPayConfig, http: HttpClientInterface | None = None):
        self.config = config
        self.hash_generator = HashGenerator(config.secret_key)
        self.http = http if http is not None else HttpClient(config.timeout, config.verify_ssl)

    def _payload(self, identifier: str):
        c = self.config
        return {"loginId": c.login_id, "password": c.password, "merchantID": c.merchant_id,
                "hash": self.hash_generator.for_session(c.merchant_id, c.login_id, c.password, identifier)}

    @staticmethod
    def _assert_success(result):
        if result.get("code") is not None and int(result["code"]) != 0:
            raise ApiException(int(result["code"]), str(result.get("errorDetails") or "Unknown error"))

    def open_session(self, transaction: ToanchetPayTransaction) -> OpenSessionResponse:
        data = transaction.to_dict()
        payload = self._payload(transaction.txid)
        payload["toanchetpayTransaction"] = data
        response = self.http.post_json(self.config.get_api_url("openSessionV2"), payload)
        self._assert_success(response.get("result") or response)
        return OpenSessionResponse.from_api_response(response)

    def get_transaction_status(self, payment_token_id: str) -> TransactionStatusResponse:
        payload = self._payload(payment_token_id)
        payload["paymentTokenid"] = payment_token_id
        response = self.http.post_json(self.config.get_api_url("getTxnStatus"), payload)
        self._assert_success(response)
        return TransactionStatusResponse.from_api_response(response)
