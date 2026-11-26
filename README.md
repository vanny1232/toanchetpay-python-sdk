# ToanchetPay Python SDK

Python SDK for ACLEDA ToanchetPay hosted checkout, KHQR, mobile deeplink, and payment status. Requires Python 3.10 or later. The base SDK has no runtime dependencies.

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

Add this setup to a backend module such as `payments.py`. The examples use the same client and configuration.

```python
import os
from datetime import date

from toanchetpay import (
    PaymentForm,
    ToanchetPayClient,
    ToanchetPayConfig,
    ToanchetPayException,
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
```

### Start a payment

Build `order_fields` from the order in your backend and use a unique `txid` for each payment attempt. Run the example for the service you want to use.

```python
order_fields = {
    "txid": "PAYMENT-001",
    "purchase_amount": "10.00",
    "purchase_currency": "USD",
    "purchase_date": date.today().strftime("%d-%m-%Y"),
    "purchase_desc": "Order payment",
    "invoiceid": "INV-001",
}
```

Use this helper for Standard, MPGS, and KHQR Webview. Replace the example return URLs with HTTPS routes in your app. Save the returned token with the payment attempt before sending the HTML as a `text/html` response. The customer's browser submits the form to the bank.

```python
def open_hosted_checkout(transaction: ToanchetPayTransaction) -> tuple[str, str]:
    session = client.open_session(transaction)
    html = PaymentForm(config).generate(
        session,
        transaction.to_dict(),
        success_url="https://your-store.example/payment/success",
        error_url="https://your-store.example/payment/error",
    )
    return session.payment_token_id, html
```

### Standard checkout

```python
transaction = ToanchetPayTransaction.standard(**order_fields)
payment_token_id, html = open_hosted_checkout(transaction)
```

### MPGS card checkout

Use `mpgs()` to set `paymentCard=1` for the hosted card payment flow.

```python
transaction = ToanchetPayTransaction.mpgs(**order_fields)
payment_token_id, html = open_hosted_checkout(transaction)
```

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
| `standard(...)` | [Standard checkout](#standard-checkout) |
| `mpgs(...)` | [MPGS card checkout](#mpgs-card-checkout), `paymentCard=1` |
| `khqr(...)` | [KHQR Webview](#khqr-webview), `operationType=3` |
| `khqr_string(...)` | [KHQR String](#khqr-string), `operationType=5` |
| `khqr_pos(..., terminal_id, counter_id)` | [KHQR POS](#khqr-pos), `operationType=5` |
| `deeplink(..., opr_device, call_back_url)` | [Mobile deeplink](#mobile-deeplink) |

POS and deeplink additional arguments precede `item`, `quantity`, and `expiry_time`.
Use `with_payment_card`, `with_operation_type`, `with_terminal`, and `with_deeplink` for fluent overrides.
Pass amounts and transaction fields as strings to preserve decimal formatting. API payloads use camelCase field names. Python methods and attributes use snake_case. `ToanchetPayConfig.from_dict()` also accepts the original PHP configuration aliases.

## KHQR

Save the payment token with the order's payment attempt and use it for [server-side confirmation](#confirm-a-payment).

### KHQR String

Use `ToanchetPayTransaction.khqr_string(...)` to display the QR code in your own checkout. The SDK sends `operationType=5` and exposes the bank's `qrValue` as `session.qr_value`.

```python
def open_qr_session(transaction: ToanchetPayTransaction) -> tuple[str, str]:
    session = client.open_session(transaction)
    if not session.qr_value:
        raise ToanchetPayException("The bank did not return a QR value.")
    return session.payment_token_id, session.qr_value
```

```python
transaction = ToanchetPayTransaction.khqr_string(**order_fields)
payment_token_id, qr_value = open_qr_session(transaction)
```

You can pass the returned `qr_value` directly to your app's QR renderer. To generate the image on your backend, install the optional `qr` extra and use the data URI as the checkout image's `src`.

```python
from toanchetpay import QrCodeGenerator

qr_src = QrCodeGenerator(size=300, margin=10).to_base64_data_uri(qr_value)
```

Use `QrCodeGenerator.to_png()` to serve PNG bytes.

### KHQR Webview

Use `khqr()` to display the QR code on ACLEDA's hosted payment page. The SDK sends `operationType=3`. Return the generated HTML to the customer as in Standard checkout.

```python
transaction = ToanchetPayTransaction.khqr(**order_fields)
payment_token_id, html = open_hosted_checkout(transaction)
```

### KHQR POS

Use `khqr_pos()` with your terminal and counter IDs to request a QR string for the POS display. Use the `open_qr_session` helper from KHQR String.

```python
transaction = ToanchetPayTransaction.khqr_pos(
    **order_fields,
    terminal_id="TERMINAL-001",
    counter_id="COUNTER-001",
)
payment_token_id, qr_value = open_qr_session(transaction)
```

## Mobile deeplink

Build the transaction with the customer's mobile device type and the callback URL configured for your app. The SDK exposes the bank's `deeplinkUrl` as `session.deeplink_url`.

```python
transaction = ToanchetPayTransaction.deeplink(
    **order_fields,
    opr_device="android",
    call_back_url="your-store://payment/return",
)
session = client.open_session(transaction)
if not session.deeplink_url:
    raise ToanchetPayException("The bank did not return a deeplink URL.")

payment_token_id = session.payment_token_id
deeplink_url = session.deeplink_url
```

Save the payment token and have the mobile client open `deeplink_url`. When the customer returns, verify the payment on your backend using the saved token.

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
