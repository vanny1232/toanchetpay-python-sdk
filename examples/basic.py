"""Run with merchant credentials, TOANCHETPAY_TXID, and TOANCHETPAY_PURCHASE_DATE (DD-MM-YYYY)."""
import os
from toanchetpay import ToanchetPayClient, ToanchetPayConfig, ToanchetPayTransaction


def main():
    config = ToanchetPayConfig.from_dict({
        key: os.environ["TOANCHETPAY_" + key.upper()]
        for key in ("merchant_id", "login_id", "password", "secret_key", "merchant_name")
    })
    client = ToanchetPayClient(config)
    tx = ToanchetPayTransaction.khqr_string(
        os.environ["TOANCHETPAY_TXID"], "10.00", "USD",
        os.environ["TOANCHETPAY_PURCHASE_DATE"], "Example order", "INV-001",
    )
    session = client.open_session(tx)
    print("Payment token:", session.payment_token_id)
    print("QR value:", session.qr_value)


if __name__ == "__main__":
    main()
