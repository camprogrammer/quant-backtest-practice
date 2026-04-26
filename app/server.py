from pathlib import Path

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.backtest import TICKERS, backtest_for_ticker, download_ticker_data

BASE_DIR = Path(__file__).resolve().parent.parent

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app = FastAPI(title="Quant Backtest")


@app.get("/", response_class=HTMLResponse)
def index(request: Request, ticker: str = Query("AAPL")):
    result = backtest_for_ticker(ticker)
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "tickers": TICKERS,
            "selected_ticker": ticker,
            "result": result,
        },
    )


@app.post("/refresh/{ticker}")
def refresh_ticker(ticker: str):
    download_ticker_data(ticker)
    return {"status": "ok", "ticker": ticker}
