# ToanchetPay Python SDK

Python SDK for ACLEDA ToanchetPay hosted checkout, payment status, and KHQR. Requires Python 3.10 or later. The base SDK has no runtime dependencies.

## Install

Run this in your project's active virtual environment to install the published package from PyPI.

```sh
python -m pip install toanchetpay-sdk
```

Use `python -m pip install "toanchetpay-sdk[qr]"` if your project generates PNG QR codes. In Python, import the package as `toanchetpay`.

The examples below target `1.0.1`. If PyPI installs `1.0.0`, install from this checkout to get the payment request and status updates. Follow the [local installation steps](https://github.com/vanny1232/toanchetpay-python-sdk/blob/main/INSTALL.md#install-from-a-local-checkout).

For virtual environments, project dependencies, and wheels, see the [installation guide](https://github.com/vanny1232/toanchetpay-python-sdk/blob/main/INSTALL.md).

## Integrate hosted checkout

### Configure your backend

Set these environment variables in the process that runs your app. Use the credentials supplied for your ACLEDA merchant account.

| Variable | Value |
| --- | --- |
| `TOANCHETPAY_MERCHANT_ID` | Merchant ID |
| `TOANCHETPAY_LOGIN_ID` | API login ID |
| `TOANCHETPAY_PASSWORD` | API password |
| `TOANCHETPAY_SECRET_KEY` | Signing secret |
| `TOANCHETPAY_MERCHANT_NAME` | Merchant name used in the bank URL |
| `TOANCHETPAY_BASE_URL` | Optional bank host. Defaults to `https://epaymentuat.acledabank.com.kh` for testing. Set this to the host supplied by ACLEDA for production. |

Keep credentials in your backend environment or secret store. TLS verification is enabled by default and requests have a 30-second timeout.

### Start a payment

Add this code to a backend module such as `payments.py`. Pass the order details and decimal amount string from your backend. Use a unique transaction ID for each payment attempt and replace the example return URLs with HTTPS routes in your app.

```python
import os
from datetime import date

from toanchetpay import (
    PaymentForm,
    ToanchetPayClient,
    ToanchetPayConfig,
    ToanchetPayTransaction,
)

config = ToanchetPayConfig(
    merchant_id=os.environ["TOANCHETPAY_MERCHANT_ID"],
    login_id=os.environ["TOANCHETPAY_LOGIN_ID"],
    password=os.environ["TOANCHETPAY_PASSWORD"],
    secret_key=os.environ["TOANCHETPAY_SECRET_KEY"],
    merchant_name=os.environ["TOANCHETPAY_MERCHANT_NAME"],
    base_url=os.getenv("TOANCHETPAY_BASE_URL", "https://epaymentuat.acledabank.com.kh"),
)
client = ToanchetPayClient(config)


def start_checkout(
    txid: str, invoice_id: str, amount: str, currency: str, purchase_date: date
) -> tuple[str, str]:
    transaction = ToanchetPayTransaction.standard(
        txid=txid,
        purchase_amount=amount,
        purchase_currency=currency,
        purchase_date=purchase_date.strftime("%d-%m-%Y"),
        purchase_desc="Order payment",
        invoiceid=invoice_id,
    )
    session = client.open_session(transaction)
    html = PaymentForm(config).generate(
        session,
        transaction.to_dict(),
        success_url="https://your-store.example/payment/success",
        error_url="https://your-store.example/payment/error",
    )
    return session.payment_token_id, html
```

Call `start_checkout` from your checkout handler. Save the returned payment token with the order's payment attempt before returning the generated HTML as a `text/html` response. The page submits a form to the bank from the customer's browser.

### Confirm a payment

When the customer returns or your backend checks a pending payment, look up the attempt in your database and use its stored token. Add this function to the same backend module.

```python
def payment_is_confirmed(payment_token_id: str) -> bool:
    status = client.get_transaction_status(payment_token_id)
    return status.is_success() and status.is_confirmed()
```

Mark the order paid only after the backend confirms the stored payment attempt. Make that update safe to repeat if the customer reloads the return page or a scheduled check runs at the same time. If the status request raises an SDK error, leave the attempt unverified and handle the error using your application's payment status flow.

## Payment types

All factories take the six transaction fields shown above. The optional arguments default to `item="1"`, `quantity="1"`, and `expiry_time="5"`.

| Factory | Additional fields / behavior |
| --- | --- |
| `standard(...)` | Hosted payment page |
| `mpgs(...)` | `paymentCard=1` |
| `khqr(...)` | [KHQR Webview](#khqr-webview), `operationType=3` |
| `khqr_string(...)` | [KHQR String](#khqr-string), `operationType=5` |
| `khqr_pos(..., terminal_id, counter_id)` | QR payload with terminal and counter, `operationType=5` |
| `deeplink(..., opr_device, call_back_url)` | Mobile device and callback |

POS and deeplink additional arguments precede `item`, `quantity`, and `expiry_time`.
Use `with_payment_card`, `with_operation_type`, `with_terminal`, and `with_deeplink` for fluent overrides.
Pass amounts and transaction fields as strings to preserve decimal formatting. API payloads use camelCase field names. Python methods and attributes use snake_case. `ToanchetPayConfig.from_dict()` also accepts the original PHP configuration aliases.

## KHQR

Both examples use the `client` and `config` from the [backend setup](#start-a-payment). Save the payment token with the order's payment attempt and use it for [server-side confirmation](#confirm-a-payment).

### KHQR String

Use `ToanchetPayTransaction.khqr_string(...)` to display the QR code in your own checkout. The SDK sends `operationType=5` and exposes the bank's `qrValue` as `session.qr_value`.

```python
from toanchetpay import ToanchetPayException


def start_khqr_string(
    txid: str, invoice_id: str, amount: str, currency: str, purchase_date: date
) -> tuple[str, str]:
    transaction = ToanchetPayTransaction.khqr_string(
        txid=txid,
        purchase_amount=amount,
        purchase_currency=currency,
        purchase_date=purchase_date.strftime("%d-%m-%Y"),
        purchase_desc="Order payment",
        invoiceid=invoice_id,
    )
    session = client.open_session(transaction)
    if not session.qr_value:
        raise ToanchetPayException("The bank did not return a QR value.")
    return session.payment_token_id, session.qr_value
```

You can pass the returned `qr_value` directly to your app's QR renderer. To generate the image on your backend, install the optional `qr` extra and use the data URI as the checkout image's `src`.

```python
from toanchetpay import QrCodeGenerator

qr_src = QrCodeGenerator(size=300, margin=10).to_base64_data_uri(qr_value)
```

Use `QrCodeGenerator.to_png()` to serve PNG bytes. For a POS payment, use `ToanchetPayTransaction.khqr_pos(...)` with the additional `terminal_id` and `counter_id` fields.

### KHQR Webview

Use `ToanchetPayTransaction.khqr(...)` to display the QR code on ACLEDA's hosted payment page. The SDK sends `operationType=3`. Open the session and generate the payment form with your app's HTTPS return URLs.

```python
def start_khqr_webview(
    txid: str, invoice_id: str, amount: str, currency: str, purchase_date: date
) -> tuple[str, str]:
    transaction = ToanchetPayTransaction.khqr(
        txid=txid,
        purchase_amount=amount,
        purchase_currency=currency,
        purchase_date=purchase_date.strftime("%d-%m-%Y"),
        purchase_desc="Order payment",
        invoiceid=invoice_id,
    )
    session = client.open_session(transaction)
    html = PaymentForm(config).generate(
        session,
        transaction.to_dict(),
        success_url="https://your-store.example/payment/success",
        error_url="https://your-store.example/payment/error",
    )
    return session.payment_token_id, html
```

Return the generated HTML as a `text/html` response. The customer's browser submits the form to the bank, which displays the QR code.

## Errors and custom transport

Catch `ValidationException` for invalid input, `HttpException` for transport or JSON errors (`status_code`), or `ApiException` for nonzero bank API codes (`api_code`, `api_message`). All extend `ToanchetPayException`. Successful SDK responses expose the original JSON in `.raw`.

Inject a transport with `ToanchetPayClient(config, http=your_transport)`. It must implement `post_json(url, payload) -> dict`. The default transport uses Python's standard library and does not automatically retry payments.

Enable `DEBUG` logging for `toanchetpay.http` to see each call made by the default transport.
The log shows the endpoint, HTTP status, and JSON structure with sensitive values redacted.

## Verification

```sh
python -m unittest discover -s tests -v
```

The tests use fake bank responses and mocked HTTP without credentials or network access. For a live checkout test, use your ACLEDA UAT credentials.
