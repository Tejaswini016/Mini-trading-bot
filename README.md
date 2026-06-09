# Binance Futures Testnet Trading Bot

## Overview

This project is a production-oriented Python 3.10+ command-line application
for placing USDT-M orders on Binance Futures Testnet. It uses
`python-binance`, a small service layer, strict local validation, typed domain
models, rotating logs, and user-friendly error handling.

The application submits orders only to:

```text
https://testnet.binancefuture.com
```

## Features

- MARKET, LIMIT, and bonus STOP-LIMIT orders
- BUY and SELL sides
- Decimal-safe quantity and price handling
- API credentials loaded from a local `.env` file
- Explicit Binance USDT-M Futures Testnet endpoint
- Reusable client and order service classes
- Input validation before any API request
- Authentication, exchange, network, and unexpected error handling
- Rotating file logs with five 5 MB backups
- Dependency-injected components and unit tests
- Stable exit codes for automation:
  - `0`: order submitted successfully
  - `1`: configuration, API, network, or unexpected failure
  - `2`: invalid command-line input

## Project Structure

```text
trading_bot/
|-- bot/
|   |-- __init__.py
|   |-- client.py
|   |-- orders.py
|   |-- validators.py
|   |-- logging_config.py
|   `-- exceptions.py
|-- logs/
|   |-- .gitkeep
|   `-- trading.log
|-- samples/
|   |-- market_success.log
|   |-- limit_success.log
|   `-- error.log
|-- tests/
|   |-- __init__.py
|   |-- test_cli.py
|   |-- test_client.py
|   |-- test_orders.py
|   `-- test_validators.py
|-- cli.py
|-- .env.example
|-- .gitignore
|-- requirements.txt
`-- README.md
```

## Installation

Python 3.10 or newer is required.

```bash
git clone <repository-url>
cd trading_bot
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

## Setup Binance Futures Testnet

1. Open [Binance Futures Testnet](https://testnet.binancefuture.com/).
2. Sign in with a supported account.
3. Create a Futures Testnet API key and secret.
4. Ensure the key has Futures trading permission.
5. Obtain test USDT from the testnet faucet when available.
6. Use testnet credentials only. Production Binance credentials are not
   appropriate for this application.

Binance applies symbol-specific quantity, price, precision, and notional
filters. Valid local input may still be rejected by the exchange if it does
not satisfy the current filters for the selected symbol.

## Configure API Keys

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

On macOS or Linux:

```bash
cp .env.example .env
```

Edit `.env`:

```dotenv
BINANCE_API_KEY=your_key
BINANCE_API_SECRET=your_secret
```

The `.env` file is ignored by Git. Never commit API credentials.

## Running Examples

Commands are shown on multiple lines for readability.

### MARKET BUY

Windows PowerShell:

```powershell
python cli.py `
  --symbol BTCUSDT `
  --side BUY `
  --type MARKET `
  --quantity 0.001
```

macOS or Linux:

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

### LIMIT SELL

Windows PowerShell:

```powershell
python cli.py `
  --symbol BTCUSDT `
  --side SELL `
  --type LIMIT `
  --quantity 0.001 `
  --price 120000
```

macOS or Linux:

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 120000
```

### STOP-LIMIT SELL

`--price` is the limit order price and `--stop-price` is the trigger price.

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type STOP-LIMIT \
  --quantity 0.001 \
  --price 119000 \
  --stop-price 119500
```

## Console Output

Successful calls print both a normalized request and response:

```text
---
## Order Request Summary
Symbol: BTCUSDT
Side: BUY
Type: MARKET
Quantity: 0.001
Price: N/A
---

## Order Response
Order ID: 100000001
Status: FILLED
Executed Quantity: 0.001
Average Price: 70125.40

Result: SUCCESS
----------------
```

## Logging

Runtime logs are written to `logs/trading.log` using:

```text
timestamp | level | module | message
```

The logger records incoming CLI values, API order payloads, API responses,
validation failures, authentication errors, Binance API errors, network
failures, and unexpected exceptions. Credentials are never included in an
order payload or log message.

`RotatingFileHandler` rotates the file at 5 MB and retains five backups.
Representative logs are included in `samples/`:

- `samples/market_success.log`
- `samples/limit_success.log`
- `samples/error.log`

## Error Handling

The application presents concise messages for:

- empty or malformed symbols
- invalid sides and order types
- non-positive or non-finite numeric values
- missing LIMIT price
- missing STOP-LIMIT price or stop price
- invalid Binance symbols and exchange filter failures
- invalid or unauthorized API credentials
- network and request failures
- unexpected internal errors

Detailed exception traces are retained in `logs/trading.log` for diagnosis.

## Assumptions

- Orders target Binance USDT-M Futures Testnet, not spot or coin-margined
  futures.
- LIMIT and STOP-LIMIT orders use `GTC` time in force.
- `STOP-LIMIT` maps to Binance Futures order type `STOP` with `price` and
  `stopPrice`. Current `python-binance` versions automatically route this
  conditional type to Binance's Futures algo-order endpoint.
- One-way position mode is assumed. Hedge mode may require a `positionSide`
  extension.
- Binance remains the source of truth for symbol availability, precision,
  minimum quantity, tick size, and notional rules.
- MARKET orders do not accept `--price`; non-STOP orders do not accept
  `--stop-price`. This catches accidental input early.
- A successful result means Binance accepted the request. A LIMIT or
  STOP-LIMIT order may have status `NEW` and no executed quantity.
