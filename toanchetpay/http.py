import json
import logging
import re
import ssl
from http.client import HTTPException as HTTPProtocolError
from typing import Protocol, Any
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from .exceptions import HttpException


_logger = logging.getLogger(__name__)
_TRACE_NUMBER_FIELDS = {
    "code", "confirmDate", "expiryTime", "feeAmount", "item", "operationType",
    "paymentCard", "purchaseAmount", "purchaseDate", "purchaseType", "quantity",
    "savetoken", "TxDirection",
}


def _redact_payload(value, key=None):
    if isinstance(value, dict):
        return {name: _redact_payload(item, name) for name, item in value.items()}
    if isinstance(value, list):
        return [_redact_payload(item) for item in value]
    if value is None:
        return None
    if key in _TRACE_NUMBER_FIELDS and re.fullmatch(r"[0-9.-]+", str(value)):
        return value
    if key == "purchaseCurrency" and re.fullmatch(r"[A-Za-z]{3}", str(value)):
        return value
    return "[redacted]"


class HttpClientInterface(Protocol):
    def post_json(self, url: str, payload: dict[str, Any]) -> dict[str, Any]: ...


class HttpClient:
    """Standard-library JSON transport; no automatic payment retries."""
    def __init__(self, timeout: float = 30, verify_ssl: bool = True, default_headers=None):
        self.timeout = timeout
        self.context = ssl.create_default_context()
        if not verify_ssl:
            self.context.check_hostname = False
            self.context.verify_mode = ssl.CERT_NONE
        self.headers = {"Content-Type": "application/json", "Accept": "application/json",
                        **(default_headers or {})}

    def post_json(self, url: str, payload: dict[str, Any]) -> dict[str, Any]:
        trace = _logger.isEnabledFor(logging.DEBUG)
        endpoint = None
        status = None
        request_logged = False
        if trace:
            route = url.split("?", 1)[0].split("#", 1)[0].rsplit("/", 1)[-1]
            endpoint = route if route in ("openSessionV2", "getTxnStatus") else "[custom endpoint]"
        try:
            try:
                body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
            except (ValueError, TypeError) as exc:
                raise HttpException("Failed to JSON-encode request payload.") from exc
            if trace:
                _logger.debug("Request: POST %s %s", endpoint, json.dumps(_redact_payload(json.loads(body))))
                request_logged = True
            request = Request(url, data=body, headers=self.headers, method="POST")
            try:
                with urlopen(request, timeout=self.timeout, context=self.context) as response:
                    status = response.status
                    if not 200 <= status < 300:
                        raise HttpException(f"HTTP {status} received from ACLEDA API.", status)
                    raw = response.read()
            except HTTPError as exc:
                raise HttpException(f"HTTP {exc.code} received from ACLEDA API.", exc.code) from exc
            except (URLError, OSError, HTTPProtocolError) as exc:
                raise HttpException("Network error while contacting ACLEDA API.") from exc
            try:
                decoded = json.loads(raw)
            except (ValueError, UnicodeError) as exc:
                raise HttpException("Failed to decode JSON response.") from exc
            if not isinstance(decoded, dict):
                raise HttpException("Expected a JSON object in the API response.")
        except Exception as exc:
            if trace:
                if not request_logged:
                    _logger.debug("Request: POST %s [body unavailable]", endpoint)
                http_status = getattr(exc, "status_code", 0) or status
                _logger.debug("Response: POST %s HTTP %s (%s)", endpoint, http_status or "-", type(exc).__name__)
            raise
        if trace:
            _logger.debug("Response: POST %s HTTP %s %s", endpoint, status, json.dumps(_redact_payload(decoded)))
        return decoded
