# Quant Backtest Dashboard

This project runs a moving-average backtest server for four tickers:

- AAPL
- ORCL
- 005930.KS
- 000660.KS

## Local run

```bash
source .venv/bin/activate
./.venv/bin/pip install -r requirements.txt
./.venv/bin/python download_data.py
./.venv/bin/python main.py
```

Open `http://localhost:8000` in a browser.

## Docker run

```bash
docker compose up --build
```

Open `http://localhost:8000` in a browser.

Postgres is also started with this stack.

- Host: `localhost`
- Port: `5432`
- Database: `quant_db`
- User: `quant_user`
- Password: `quant_pass`

## What it shows

- Price chart
- 5-day and 20-day moving averages
- Buy and sell markers
- Total return
- Annualized return
- Maximum drawdown
- Recent trade list
