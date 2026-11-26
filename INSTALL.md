# Install ToanchetPay in a Python project

## Set up a virtual environment

Use Python 3.10 or later. If your project already has a virtual environment, activate it and continue to installation. Otherwise, run this from your application's root directory.

```shell
python -m venv .venv
```

On Windows PowerShell, activate it with the following command.

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux, run the following command.

```sh
source .venv/bin/activate
```

## Install from PyPI

Run this in your application's environment to install the [published package](https://pypi.org/project/toanchetpay-sdk/).

```shell
python -m pip install toanchetpay-sdk
```

For PNG QR generation, install the `qr` extra.

```shell
python -m pip install "toanchetpay-sdk[qr]"
```

Add `toanchetpay-sdk` to your project's `requirements.txt` or to the existing `[project].dependencies` list in `pyproject.toml`. Use `toanchetpay-sdk[qr]` as the dependency if your app generates QR images. Pin or lock the version according to your project's dependency workflow. If you use `requirements.txt`, run `python -m pip install -r requirements.txt` to install the recorded dependencies.

## Install from a local checkout

To use the code from this checkout, run one of the following commands from its root while your application's environment is active.

```shell
python -m pip install .
# With PNG QR generation:
python -m pip install ".[qr]"
```

You can also install it from your application's root by passing the path to the checkout. For example, if the SDK checkout is a sibling directory, run the following command.

```shell
python -m pip install "../toanchetpay-python-sdk"
```

If you have a built wheel, pass its path to `pip`. For example, from a checkout with a `1.0.1` wheel in `dist`, run the following command.

```shell
python -m pip install "dist/toanchetpay_sdk-1.0.1-py3-none-any.whl"
```

## Verify the installation

Run these commands from your application's root with the same interpreter your app uses. The first displays the installed distribution and its version. The second checks that Python can import the SDK.

```shell
python -m pip show toanchetpay-sdk
python -c "from toanchetpay import ToanchetPayClient; print(ToanchetPayClient.__name__)"
```

To set merchant environment variables, start a checkout, and verify payment status, follow the [backend integration guide](README.md#integrate-hosted-checkout).
