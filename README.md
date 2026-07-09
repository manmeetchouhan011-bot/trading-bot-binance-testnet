
# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application that places MARKET, LIMIT, and
STOP_LIMIT (bonus) orders on the Binance Futures Testnet, with input
validation, structured logging, and clear error handling.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py           # Binance Futures Testnet REST client (signed/unsigned requests)
    orders.py            # Order placement + request/response summaries
    validators.py        # CLI input validation -> OrderRequest
    logging_config.py    # Rotating file + console logging setup
  cli.py                  # CLI entry point (argparse)
  generate_sample_logs.py # Produces illustrative log output using a mocked API (see note below)
  logs/
    trading_bot.log       # Written on every run
  requirements.txt
  README.md
```

## Setup

1. **Register a Binance Futures Testnet account**
   - Go to https://testnet.binancefuture.com
   - Log in with a GitHub account (this is how the testnet currently authenticates).

2. **Generate API credentials**
   - On the testnet site, go to the API Key section and generate a key/secret pair.
   - These are testnet-only credentials — they do not work on real Binance and carry no real funds.

3. **Install dependencies** (Python 3.9+)
   ```bash
   python3 -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. **Set your API credentials** as environment variables (recommended, avoids
   them ending up in shell history):
   ```bash
   export BINANCE_API_KEY="your_testnet_api_key"
   export BINANCE_API_SECRET="your_testnet_api_secret"
   ```
   Alternatively pass `--api-key` / `--api-secret` directly on the command line.

## How to Run

**Market order:**
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

**Limit order:**
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 61000
```

**Stop-limit order (bonus order type):**
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT \
    --quantity 0.01 --price 59000 --stop-price 59500
```

Each run prints:
- an order request summary (symbol, side, type, quantity, price if applicable)
- the raw order response fields (`orderId`, `status`, `executedQty`, `avgPrice`)
- a clear `SUCCESS` / `FAILED` message

Every request, response, and error is also written to `logs/trading_bot.log`
(rotating at 2 MB, 5 backups kept), independent of what's printed to the console.

### CLI options

| Flag | Required | Notes |
|---|---|---|
| `--symbol` | yes | e.g. `BTCUSDT` |
| `--side` | yes | `BUY` or `SELL` |
| `--type` | yes | `MARKET`, `LIMIT`, or `STOP_LIMIT` |
| `--quantity` | yes | must be > 0 |
| `--price` | for LIMIT/STOP_LIMIT | must be > 0 |
| `--stop-price` | for STOP_LIMIT | must be > 0 |
| `--time-in-force` | no | default `GTC` |
| `--api-key` / `--api-secret` | no if env vars set | overrides env vars |
| `--base-url` | no | default `https://testnet.binancefuture.com` |
| `--log-level` | no | console verbosity, default `INFO` |

## Design Notes

- **Layering**: `cli.py` only handles argument parsing and presentation.
  `bot/validators.py` turns raw strings into a validated `OrderRequest`.
  `bot/client.py` is the only place that talks HTTP to Binance (manual
  HMAC-SHA256 request signing, per Binance's Futures API spec). `bot/orders.py`
  sits in between, converting client/API exceptions into a normalized
  `OrderResult` so the CLI never has to know about HTTP status codes directly.
- **Logging**: a single shared logger (`trading_bot`) writes DEBUG+ to
  `logs/trading_bot.log` and INFO+ (configurable) to the console. API
  signatures are redacted before being logged.
- **Error handling**: three failure modes are handled distinctly —
  input validation errors (exit code 2, no API call made), Binance API
  errors such as invalid symbol / insufficient margin (`BinanceAPIError`),
  and network-level failures such as timeouts or DNS issues
  (`BinanceNetworkError`). All are logged and reported with a non-zero
  exit code so the tool is safe to script/automate.
- **Why direct REST calls instead of `python-binance`**: keeps the
  dependency footprint to just `requests`, and makes the signing/auth
  mechanics explicit and easy to review, rather than hidden inside a
  third-party client.

## Assumptions

- The Testnet API is reachable and the account has been funded with the
  free testnet USDT balance (the testnet UI provides a faucet for this).
- `quantity` and `price` precision/step-size (`LOT_SIZE` / `PRICE_FILTER`
  exchange filters) are assumed to be handled by choosing sensible values
  for the symbol (e.g. `0.01` for `BTCUSDT`); the bot does not fetch
  `exchangeInfo` to auto-round inputs, since that was outside the stated
  core requirements.
- `STOP_LIMIT` orders map to Binance's `STOP` order type (Futures API does
  not have a distinct `STOP_LIMIT` enum; `STOP` with both `price` and
  `stopPrice` set is the closest equivalent).
- Only one order is placed per CLI invocation, matching "accept and
  validate user input via CLI" — no interactive REPL/menu was required
  by the core spec (see bonus note below).

## About `generate_sample_logs.py` and the included sample log

This development environment has no network access to Binance's servers
(only package registries are reachable), so genuine live-testnet log
entries could not be produced here. `generate_sample_logs.py` mocks only
the HTTP transport layer (`requests.Session.request`) — everything else
(validation, signing, logging, response parsing, CLI-facing summaries) is
the real, unmodified code path. Running it reproduces the exact log format
you'll see from `logs/trading_bot.log` when running `cli.py` for real
against your own Testnet account:

```bash
python generate_sample_logs.py
```

**Before submitting, replace `logs/trading_bot.log` with a fresh log
produced by running `cli.py` against your own funded Testnet account for
at least one real MARKET order and one real LIMIT order**, as required
by the task deliverables.

## Bonus Implemented

- **Third order type**: `STOP_LIMIT`, mapped to Binance's `STOP` futures
  order type (requires both `--price` and `--stop-price`).
