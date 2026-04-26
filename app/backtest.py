from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import yfinance as yf
from plotly.io import to_html

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
INITIAL_CAPITAL = 10_000.0
SHORT_WINDOW = 5
LONG_WINDOW = 20

TICKERS: dict[str, str] = {
    "AAPL": "Apple",
    "ORCL": "Oracle",
    "005930.KS": "Samsung Electronics",
    "000660.KS": "SK hynix",
}


@dataclass
class BacktestSummary:
    initial_capital: float
    final_value: float
    total_return: float
    annualized_return: float
    max_drawdown: float
    trade_count: int


@dataclass
class BacktestResult:
    ticker: str
    label: str
    price_data: pd.DataFrame
    trades: list[dict[str, Any]]
    summary: BacktestSummary
    chart_html: str


def csv_path_for_ticker(ticker: str) -> Path:
    return DATA_DIR / f"{ticker.replace('/', '_')}.csv"


def download_ticker_data(ticker: str, period: str = "2y") -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df = yf.download(ticker, period=period, interval="1d", auto_adjust=True, progress=False)
    if df.empty:
        raise ValueError(f"No price data returned for {ticker}")

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df.reset_index()[["Date", "Close"]].rename(columns={"Date": "date", "Close": "close"})
    path = csv_path_for_ticker(ticker)
    df.to_csv(path, index=False)
    return path


def ensure_ticker_data(ticker: str) -> Path:
    path = csv_path_for_ticker(ticker)
    if not path.exists():
        return download_ticker_data(ticker)
    return path


def load_price_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["date"])
    return df.sort_values("date").reset_index(drop=True)


def run_backtest(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    result = df.copy()
    result["ma_short"] = result["close"].rolling(window=SHORT_WINDOW).mean()
    result["ma_long"] = result["close"].rolling(window=LONG_WINDOW).mean()
    result["signal"] = (result["ma_short"] > result["ma_long"]).astype(int)
    result["position_change"] = result["signal"].diff().fillna(0)

    cash = INITIAL_CAPITAL
    shares = 0.0
    trades: list[dict[str, Any]] = []
    portfolio_values: list[float] = []

    for row in result.itertuples():
        price = float(row.close)
        date = row.date.strftime("%Y-%m-%d")

        if row.position_change == 1 and cash > 0:
            shares = cash / price
            cash = 0.0
            trades.append({"date": date, "action": "BUY", "price": price})
        elif row.position_change == -1 and shares > 0:
            cash = shares * price
            shares = 0.0
            trades.append({"date": date, "action": "SELL", "price": price})

        portfolio_values.append(cash + shares * price)

    result["portfolio_value"] = portfolio_values
    result["drawdown"] = result["portfolio_value"] / result["portfolio_value"].cummax() - 1.0
    return result, trades


def calculate_summary(result: pd.DataFrame, trades: list[dict[str, Any]]) -> BacktestSummary:
    final_value = float(result["portfolio_value"].iloc[-1])
    total_return = final_value / INITIAL_CAPITAL - 1.0
    days = max(len(result), 1)
    annualized_return = final_value / INITIAL_CAPITAL
    annualized_return = annualized_return ** (252 / days) - 1.0
    max_drawdown = float(result["drawdown"].min())
    return BacktestSummary(
        initial_capital=INITIAL_CAPITAL,
        final_value=final_value,
        total_return=total_return,
        annualized_return=annualized_return,
        max_drawdown=max_drawdown,
        trade_count=len(trades),
    )


def build_chart(result: pd.DataFrame, trades: list[dict[str, Any]], label: str) -> str:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=result["date"], y=result["close"], mode="lines", name="Close"))
    fig.add_trace(go.Scatter(x=result["date"], y=result["ma_short"], mode="lines", name=f"MA {SHORT_WINDOW}"))
    fig.add_trace(go.Scatter(x=result["date"], y=result["ma_long"], mode="lines", name=f"MA {LONG_WINDOW}"))

    if trades:
        trade_df = pd.DataFrame(trades)
        buys = trade_df[trade_df["action"] == "BUY"]
        sells = trade_df[trade_df["action"] == "SELL"]
        if not buys.empty:
            fig.add_trace(
                go.Scatter(
                    x=pd.to_datetime(buys["date"]),
                    y=buys["price"],
                    mode="markers",
                    name="Buy",
                    marker={"symbol": "triangle-up", "size": 11},
                )
            )
        if not sells.empty:
            fig.add_trace(
                go.Scatter(
                    x=pd.to_datetime(sells["date"]),
                    y=sells["price"],
                    mode="markers",
                    name="Sell",
                    marker={"symbol": "triangle-down", "size": 11},
                )
            )

    fig.update_layout(
        title=f"{label} Moving Average Backtest",
        template="plotly_white",
        height=620,
        margin={"l": 40, "r": 20, "t": 60, "b": 40},
        legend={"orientation": "h", "y": 1.02, "x": 0},
    )
    return to_html(fig, full_html=False, include_plotlyjs="cdn")


def backtest_for_ticker(ticker: str) -> BacktestResult:
    if ticker not in TICKERS:
        raise KeyError(f"Unsupported ticker: {ticker}")

    path = ensure_ticker_data(ticker)
    df = load_price_data(path)
    result, trades = run_backtest(df)
    summary = calculate_summary(result, trades)
    label = TICKERS[ticker]
    chart_html = build_chart(result, trades, label)
    return BacktestResult(
        ticker=ticker,
        label=label,
        price_data=result,
        trades=trades,
        summary=summary,
        chart_html=chart_html,
    )
