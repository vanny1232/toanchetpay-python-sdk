import hashlib
import hmac
import unittest
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError, URLError
from toanchetpay import *


class FakeHttp:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def post_json(self, url, payload):
        self.calls.append((url, payload))
        return self.response


class SDKTests(unittest.TestCase):
    def setUp(self):
        self.config = ToanchetPayConfig("MID", "USER", "PASS", "secret", "SHOP")
        self.args = ("TX1", "10.00", "USD", "20261019", "Order", "INV1")

    def test_hash_compatibility(self):
        expected = hmac.new(b"secret", b"MIDUSERPASSTX1", hashlib.sha512).hexdigest().upper()
        generator = HashGenerator("secret")
        self.assertEqual(expected, generator.for_session("MID", "USER", "PASS", "TX1"))
        self.assertEqual(expected, generator.for_status("MID", "USER", "PASS", "TX1"))

    def test_factories(self):
        tx = ToanchetPayTransaction
        self.assertNotIn("operationType", tx.standard(*self.args).to_dict())
        self.assertEqual("1", tx.mpgs(*self.args).to_dict()["paymentCard"])
        self.assertEqual("3", tx.khqr(*self.args).to_dict()["operationType"])
        pos = tx.khqr_pos(*self.args, "TERM", "COUNT").to_dict()
        self.assertEqual(("5", "TERM", "COUNT"), (pos["operationType"], pos["terminalId"], pos["counterId"]))
        self.assertEqual("app://callback", tx.deeplink(*self.args, "ios", "app://callback").to_dict()["callBackUrl"])
        with self.assertRaises(ValidationException):
            tx.standard(*self.args).with_operation_type("5").to_dict()
        with self.assertRaises(ValidationException):
            tx.standard("", *self.args[1:]).to_dict()

    def test_config(self):
        c = ToanchetPayConfig.from_dict(dict(merchantId="MID", loginId="USER", password="PASS", secretKey="secret", merchantName="SHOP"))
        self.assertEqual(c, self.config)
        self.assertTrue(c.get_api_url("/getTxnStatus").endswith("/getTxnStatus"))
        self.assertNotIn("secret", repr(c))
        with self.assertRaises(ValidationException):
            ToanchetPayConfig.from_dict({})

    def test_open_session_wire_format(self):
        response = {"result": {"code": "0", "sessionid": "S1", "qrValue": "QR", "deeplinkUrl": "app://pay",
                              "TxDirection": "1", "xTran": {"paymentTokenid": "P1", "purchaseAmount": "10.00"}}}
        http = FakeHttp(response)
        session = ToanchetPayClient(self.config, http).open_session(ToanchetPayTransaction.khqr(*self.args))
        url, payload = http.calls[0]
        self.assertTrue(url.endswith("/openSessionV2"))
        self.assertEqual("MID", payload["merchantID"])
        self.assertEqual("3", payload["toanchetpayTransaction"]["operationType"])
        self.assertEqual("10.00", payload["toanchetpayTransaction"]["purchaseAmount"])
        self.assertEqual(("S1", "P1", 10.0), (session.session_id, session.payment_token_id, session.purchase_amount))
        self.assertTrue(session.has_qr_value() and session.has_deeplink_url())
        self.assertEqual(response, session.raw)

    def test_status_and_api_error(self):
        http = FakeHttp({"code": 0, "xTran": {"confirmDate": "123", "invoiceid": "INV1", "savetoken": "1"}})
        client = ToanchetPayClient(self.config, http)
        status = client.get_transaction_status("P1")
        self.assertTrue(status.is_success() and status.is_confirmed())
        self.assertEqual("P1", http.calls[0][1]["paymentTokenid"])
        self.assertEqual("INV1", status.invoice_id)
        for response in ({"code": 12, "errorDetails": "declined"}, {"result": {"code": 12, "errorDetails": "declined"}}):
            http.response = response
            with self.assertRaises(ApiException) as caught:
                client.open_session(ToanchetPayTransaction.standard(*self.args))
            self.assertEqual(12, caught.exception.api_code)

    def test_form_escaping(self):
        form = PaymentForm(self.config)
        session = OpenSessionResponse(session_id="S1", payment_token_id="P1")
        html = form.generate(session, {"purchaseDesc": '\"<script>alert(1)</script>'}, "https://shop.test/ok", "https://shop.test/error", "x'<>\"")
        self.assertIn("&lt;script&gt;", html)
        self.assertIn('name="paymenttokenid" value="P1"', html)
        self.assertNotIn("getElementById", html)
        with self.assertRaises(ValidationException):
            form.generate(OpenSessionResponse(), {}, "ok", "error")

    @patch("toanchetpay.http.urlopen")
    def test_http_transport(self, urlopen):
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'{"code":0}'
        urlopen.return_value.__enter__.return_value = response
        http = HttpClient()
        self.assertEqual({"code": 0}, http.post_json("https://example.test", {"test": "value"}))
        request = urlopen.call_args.args[0]
        self.assertEqual(b'{"test": "value"}', request.data)
        for body in (b"invalid", b"[]", b"null"):
            response.read.return_value = body
            with self.assertRaises(HttpException):
                http.post_json("https://example.test", {})
        urlopen.side_effect = HTTPError("https://example.test", 500, "error", {}, None)
        with self.assertRaises(HttpException) as caught:
            http.post_json("https://example.test", {})
        self.assertEqual(500, caught.exception.status_code)
        urlopen.side_effect = URLError("offline")
        with self.assertRaises(HttpException):
            http.post_json("https://example.test", {})

    def test_qr_validation(self):
        with self.assertRaises(ValidationException):
            QrCodeGenerator().to_png("")
        with self.assertRaises(ValidationException):
            QrCodeGenerator(size=0)


if __name__ == "__main__":
    unittest.main()
