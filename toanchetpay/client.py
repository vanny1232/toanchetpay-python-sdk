from .config import ToanchetPayConfig
from .security import HashGenerator
from .http import HttpClient, HttpClientInterface
from .transaction import ToanchetPayTransaction
from .responses import OpenSessionResponse, TransactionStatusResponse, _api_code, _api_result
from .exceptions import ApiException, HttpException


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
    def _parse_response(response, response_type):
        result = _api_result(response)
        code = _api_code(result)
        if code != 0:
            raise ApiException(code, str(result.get("errorDetails") or "Unknown error"))
        try:
            return response_type.from_api_response(response)
        except (TypeError, ValueError, OverflowError) as exc:
            raise HttpException("Invalid field in the ACLEDA API response.") from exc

    def open_session(self, transaction: ToanchetPayTransaction) -> OpenSessionResponse:
        data = transaction.to_dict()
        payload = self._payload(transaction.txid)
        payload["xpayTransaction"] = data
        response = self.http.post_json(self.config.get_api_url("openSessionV2"), payload)
        session = self._parse_response(response, OpenSessionResponse)
        if not session.session_id or not session.payment_token_id:
            raise HttpException("ACLEDA did not return a session ID and payment token.")
        return session

    def get_transaction_status(self, payment_token_id: str) -> TransactionStatusResponse:
        payload = self._payload(payment_token_id)
        payload["paymentTokenid"] = payment_token_id
        response = self.http.post_json(self.config.get_api_url("getTxnStatus"), payload)
        return self._parse_response(response, TransactionStatusResponse)
