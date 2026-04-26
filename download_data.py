from app.backtest import TICKERS, download_ticker_data


if __name__ == "__main__":
    for ticker, label in TICKERS.items():
        path = download_ticker_data(ticker)
        print(f"Downloaded {label} -> {path}")
