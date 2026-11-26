import hashlib
import hmac
import json
import unittest
from http.client import IncompleteRead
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
        self.args = ("TX1", "10.00", "USD", "19-10-2026", "Order", "INV1")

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
        qr = tx.khqr_string(*self.args).to_dict()
        self.assertEqual("5", qr["operationType"])
        self.assertNotIn("terminalId", qr)
        self.assertNotIn("counterId", qr)
        pos = tx.khqr_pos(*self.args, "TERM", "COUNT").to_dict()
        self.assertEqual(("5", "TERM", "COUNT"), (pos["operationType"], pos["terminalId"], pos["counterId"]))
        self.assertEqual("app://callback", tx.deeplink(*self.args, "ios", "app://callback").to_dict()["callBackUrl"])
        with self.assertRaises(ValidationException):
            tx.khqr_pos(*self.args, "TERM", "").to_dict()
        with self.assertRaises(ValidationException):
            tx.khqr_string(*self.args).with_terminal("TERM", "").to_dict()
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
        session = ToanchetPayClient(self.config, http).open_session(ToanchetPayTransaction.khqr_string(*self.args))
        url, payload = http.calls[0]
        self.assertTrue(url.endswith("/openSessionV2"))
        self.assertEqual("MID", payload["merchantID"])
        self.assertNotIn("toanchetpayTransaction", payload)
        self.assertEqual("5", payload["xpayTransaction"]["operationType"])
        self.assertEqual("10.00", payload["xpayTransaction"]["purchaseAmount"])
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

    def test_wrapped_transaction_status_and_error(self):
        reply = {"result": {"code": "0", "xTran": {"paymentTokenid": "P1", "confirmDate": 123}}}
        http = FakeHttp(reply)
        client = ToanchetPayClient(self.config, http)
        status = client.get_transaction_status("P1")
        self.assertTrue(status.is_success() and status.is_confirmed())
        self.assertEqual("P1", status.payment_token_id)
        self.assertEqual(reply, status.raw)

        http.response = {"result": {"code": -1, "errorDetails": "error", "xTran": None}}
        with self.assertRaises(ApiException) as caught:
            client.get_transaction_status("P1")
        self.assertEqual(-1, caught.exception.api_code)
        self.assertEqual("error", caught.exception.api_message)

    def test_invalid_bank_responses_raise_http_exception(self):
        http = FakeHttp({})
        client = ToanchetPayClient(self.config, http)
        for reply in ({"result": "invalid"}, {"result": {"code": 0}},
                      {"result": {"code": 0, "sessionid": "S", "xTran": "invalid"}}):
            with self.subTest(reply=reply), self.assertRaises(HttpException):
                http.response = reply
                client.open_session(ToanchetPayTransaction.standard(*self.args))
        for reply in ({"code": None}, {"code": 0, "xTran": {"confirmDate": "invalid"}}):
            with self.subTest(reply=reply), self.assertRaises(HttpException):
                http.response = reply
                client.get_transaction_status("P1")

    def test_form_escaping(self):
        form = PaymentForm(self.config)
        session = OpenSessionResponse(session_id="S1", payment_token_id="P1")
        html = form.generate(session, {"purchaseDesc": '\"<script>alert(1)</script>'}, "https://shop.test/ok", "https://shop.test/error", "x'<>\"")
        self.assertIn("&lt;script&gt;", html)
        self.assertIn('name="paymenttokenid" value="P1"', html)
        self.assertNotIn("getElementById", html)
        self.assertNotIn('name="operationType"', html)
        self.assertIn('name="operationType" value="3"', form.generate(
            session, ToanchetPayTransaction.khqr(*self.args).to_dict(), "ok", "error"))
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
        response.read.side_effect = IncompleteRead(b'{"code":', 8)
        with self.assertRaises(HttpException):
            http.post_json("https://example.test", {})
        urlopen.side_effect = HTTPError("https://example.test", 500, "error", {}, None)
        with self.assertRaises(HttpException) as caught:
            http.post_json("https://example.test", {})
        self.assertEqual(500, caught.exception.status_code)
        urlopen.side_effect = URLError("offline")
        with self.assertRaises(HttpException):
            http.post_json("https://example.test", {})

    @patch("toanchetpay.http.urlopen")
    def test_http_logs_redacted_bank_calls(self, urlopen):
        bank_reply = {"result": {"code": 0, "sessionid": "hidden-session", "qrValue": "hidden-qr",
                                 "xTran": {"paymentTokenid": "hidden-token", "purchaseAmount": "10.00"}}}
        response = urlopen.return_value.__enter__.return_value
        response.status = 200
        response.read.return_value = json.dumps(bank_reply).encode()
        response_url = "https://example.test/private-merchant/openSessionV2?secret=hidden-query"
        payload = {"password": "hidden-password", "hash": "hidden-signature",
                   "xpayTransaction": {"purchaseAmount": "10.00", "operationType": "5"}}

        with self.assertLogs("toanchetpay.http", level="DEBUG") as captured:
            self.assertEqual(bank_reply, HttpClient().post_json(response_url, payload))

        request_log, response_log = captured.output
        self.assertIn('Request: POST openSessionV2', request_log)
        self.assertIn('"xpayTransaction": {"purchaseAmount": "10.00", "operationType": "5"}', request_log)
        self.assertIn('Response: POST openSessionV2 HTTP 200', response_log)
        self.assertIn('"code": 0', response_log)
        self.assertIn('"paymentTokenid": "[redacted]"', response_log)
        self.assertNotIn("hidden-", "".join(captured.output))
        self.assertNotIn("private-merchant", request_log)
        self.assertEqual(payload, json.loads(urlopen.call_args.args[0].data))

    @patch("toanchetpay.http.urlopen")
    def test_http_logs_response_when_transport_fails(self, urlopen):
        url = "https://example.test/getTxnStatus"
        http = HttpClient()
        for failure, status in ((HTTPError(url, 503, "sensitive detail", {}, None), "503"),
                                (URLError("sensitive detail"), "-")):
            with self.subTest(status=status):
                urlopen.side_effect = failure
                with self.assertLogs("toanchetpay.http", level="DEBUG") as captured:
                    with self.assertRaises(HttpException):
                        http.post_json(url, {"paymentTokenid": "hidden-token"})
                self.assertEqual(2, len(captured.output))
                self.assertIn('Request: POST getTxnStatus {"paymentTokenid": "[redacted]"}', captured.output[0])
                self.assertIn(f"Response: POST getTxnStatus HTTP {status} (HttpException)", captured.output[1])
                self.assertNotIn("sensitive detail", "".join(captured.output))

    def test_qr_validation(self):
        with self.assertRaises(ValidationException):
            QrCodeGenerator().to_png("")
        with self.assertRaises(ValidationException):
            QrCodeGenerator(size=0)


if __name__ == "__main__":
    unittest.main()
