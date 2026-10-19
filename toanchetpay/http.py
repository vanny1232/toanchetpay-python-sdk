import json
import ssl
from typing import Protocol, Any
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from .exceptions import HttpException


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
        try:
            body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        except (ValueError, TypeError) as exc:
            raise HttpException("Failed to JSON-encode request payload.") from exc
        request = Request(url, data=body, headers=self.headers, method="POST")
        try:
            with urlopen(request, timeout=self.timeout, context=self.context) as response:
                if not 200 <= response.status < 300:
                    raise HttpException(f"HTTP {response.status} received from ACLEDA API.", response.status)
                raw = response.read()
        except HTTPError as exc:
            raise HttpException(f"HTTP {exc.code} received from ACLEDA API.", exc.code) from exc
        except (URLError, OSError, TimeoutError) as exc:
            raise HttpException("Network error while contacting ACLEDA API.") from exc
        try:
            decoded = json.loads(raw)
        except (ValueError, UnicodeError) as exc:
            raise HttpException("Failed to decode JSON response.") from exc
        if not isinstance(decoded, dict):
            raise HttpException("Expected a JSON object in the API response.")
        return decoded
