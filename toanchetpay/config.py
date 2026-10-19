from dataclasses import dataclass, field, fields
from typing import Mapping, Any
from .exceptions import ValidationException


@dataclass(frozen=True)
class ToanchetPayConfig:
    merchant_id: str
    login_id: str
    password: str = field(repr=False)
    secret_key: str = field(repr=False)
    merchant_name: str
    base_url: str = "https://epaymentuat.acledabank.com.kh"
    timeout: float = 30
    verify_ssl: bool = True

    def __post_init__(self):
        for name in ("merchant_id", "login_id", "password", "secret_key", "merchant_name"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValidationException(f"ToanchetPayConfig: '{name}' must not be empty.")
        if self.timeout <= 0:
            raise ValidationException("timeout must be positive")
        object.__setattr__(self, "base_url", self.base_url.rstrip("/"))

    @classmethod
    def from_dict(cls, config: Mapping[str, Any]):
        aliases = dict(merchant_id="merchantId", login_id="loginId", secret_key="secretKey",
                       merchant_name="merchantName", base_url="baseUrl", verify_ssl="verifySsl")
        values = {}
        for f in fields(cls):
            if f.name in config:
                values[f.name] = config[f.name]
            elif aliases.get(f.name) in config:
                values[f.name] = config[aliases[f.name]]
        for name in ("merchant_id", "login_id", "password", "secret_key", "merchant_name"):
            values.setdefault(name, "")
        return cls(**values)

    def get_merchant_base_url(self) -> str:
        return f"{self.base_url}/{self.merchant_name}"

    def get_api_url(self, endpoint: str) -> str:
        return (self.get_merchant_base_url() +
                "/XPAYConnectorServiceInterfaceImplV2/XPAYConnectorServiceInterfaceImplV2RS/" +
                endpoint.lstrip("/"))

    def get_payment_page_url(self) -> str:
        return self.get_merchant_base_url() + "/paymentPage.jsp"
