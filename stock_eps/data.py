"""Alpha Vantage weekly prices, financial statements, split adjustment, merges."""

from __future__ import annotations

import re
import time
from typing import Literal

import numpy as np
import pandas as pd
import requests
from alpha_vantage.timeseries import TimeSeries
from bs4 import BeautifulSoup


def _alphavantage_api_message(data: dict) -> str | None:
    """Return user-visible error/rate-limit text if Alpha Vantage did not return series data."""
    for key in ("Error Message", "Note", "Information"):
        val = data.get(key)
        if val:
            return str(val).strip()
    return None


def _alphavantage_rate_limit_message(msg: str) -> bool:
    m = msg.lower()
    return any(
        phrase in m
        for phrase in (
            "call frequency",
            "thank you for using alpha vantage",
            "api call volume",
            "5 calls per minute",
            "rate limit",
            "premium",
        )
    )


def get_weekly_data(api_key: str, symbol: str) -> pd.DataFrame:
    ts = TimeSeries(key=api_key, output_format="pandas")
    df, _meta = ts.get_weekly(symbol=symbol.upper())
    df = df.reset_index()
    df["date"] = pd.to_datetime(df["date"])
    df = df.rename(columns={"date": "reportedDate"})
    return df.sort_values(by="reportedDate")


def fetch_statement(
    statement: Literal["CASH_FLOW", "EARNINGS"],
    api_key: str,
    symbol: str,
):
    url = (
        f"https://www.alphavantage.co/query?function={statement}"
        f"&symbol={symbol.upper()}&apikey={api_key}"
    )

    if statement == "CASH_FLOW":
        annual_list = None
        quarterly_list = None
        for attempt in range(6):
            r = requests.get(url, timeout=60)
            if r.status_code != 200:
                return None, None
            try:
                data = r.json()
            except ValueError:
                return None, None
            if not isinstance(data, dict):
                return None, None

            msg = _alphavantage_api_message(data)
            annual_list = data.get("annualReports")
            quarterly_list = data.get("quarterlyReports")

            if annual_list is not None and quarterly_list is not None:
                break

            if msg:
                if _alphavantage_rate_limit_message(msg) and attempt < 5:
                    print(
                        f"Alpha Vantage CASH_FLOW throttled; waiting 15s "
                        f"(retry {attempt + 1}/5)...",
                        flush=True,
                    )
                    time.sleep(15)
                    continue
                print(f"Alpha Vantage CASH_FLOW: {msg}", flush=True)
                return None, None

            if attempt < 5:
                print(
                    f"CASH_FLOW missing report keys; waiting 12s (retry {attempt + 1}/5). "
                    f"Keys: {list(data.keys())}",
                    flush=True,
                )
                time.sleep(12)
                continue
            return None, None

        assert annual_list is not None and quarterly_list is not None
        cf_annual = pd.DataFrame(annual_list)
        cf_quarterly = pd.DataFrame(quarterly_list)

        if cf_quarterly.empty or "fiscalDateEnding" not in cf_quarterly.columns:
            raise RuntimeError(
                "Cash flow quarterly reports are empty or missing `fiscalDateEnding` "
                f"(often rate-limited prior response or no fundamentals for this symbol). "
                f"Columns: {list(cf_quarterly.columns)}."
            )

        cols = [
            "paymentsForRepurchaseOfCommonStock",
            "capitalExpenditures",
            "operatingCashflow",
        ]
        for cframe in (cf_quarterly, cf_annual):
            for col in cols:
                if col not in cframe.columns:
                    cframe[col] = 0
        cf_quarterly[cols] = cf_quarterly[cols].replace("None", 0)
        cf_annual[cols] = cf_annual[cols].replace("None", 0)
        return cf_annual, cf_quarterly

    annual_list = None
    quarterly_list = None
    for attempt in range(6):
        r = requests.get(url, timeout=60)
        if r.status_code != 200:
            raise RuntimeError(f"Alpha Vantage EARNINGS HTTP {r.status_code}")
        try:
            data = r.json()
        except ValueError as exc:
            raise RuntimeError("Alpha Vantage EARNINGS response was not JSON") from exc
        if not isinstance(data, dict):
            raise RuntimeError(f"Alpha Vantage EARNINGS expected a JSON object, got {type(data)!r}")

        msg = _alphavantage_api_message(data)
        annual_list = data.get("annualEarnings")
        quarterly_list = data.get("quarterlyEarnings")

        if annual_list is not None and quarterly_list is not None:
            break

        if msg:
            if _alphavantage_rate_limit_message(msg) and attempt < 5:
                wait_s = 15
                print(
                    f"Alpha Vantage rate limit / throttling; waiting {wait_s}s "
                    f"(retry {attempt + 1}/5)...",
                    flush=True,
                )
                time.sleep(wait_s)
                continue
            raise RuntimeError(
                "Alpha Vantage did not return earnings. "
                f"Message: {msg}"
            )

        if attempt < 5:
            wait_s = 12
            print(
                f"No earnings fields in response; waiting {wait_s}s "
                f"(retry {attempt + 1}/5). Keys: {list(data.keys())}",
                flush=True,
            )
            time.sleep(wait_s)
            continue

        raise RuntimeError(
            "Alpha Vantage response missing annualEarnings/quarterlyEarnings after retries. "
            f"Keys: {list(data.keys())}"
        )

    assert annual_list is not None and quarterly_list is not None
    annual = pd.DataFrame(annual_list)
    quarterly = pd.DataFrame(quarterly_list)
    if annual.empty or quarterly.empty:
        raise RuntimeError(
            f"No earnings rows for symbol {symbol.upper()} (empty annual or quarterly)."
        )

    annual["weekly"] = annual["fiscalDateEnding"].str[:7]
    quarterly["weekly"] = quarterly["reportedDate"].str[:7]

    quarterly = quarterly.replace("None", np.nan)
    quarterly["estimatedEPS"].fillna(quarterly["reportedEPS"], inplace=True)
    annual = annual.replace("None", np.nan)

    quarterly["reportedEPS"] = quarterly["reportedEPS"].astype(float)
    quarterly["reportedEPS_diff"] = quarterly["reportedEPS"].diff()
    return annual, quarterly


def fix_dtypes(frame: pd.DataFrame) -> None:
    date_cols = list(frame.filter(regex=re.compile("date", re.IGNORECASE)).columns)
    for col in date_cols:
        frame[col] = pd.to_datetime(frame[col])
    other_cols = list(set(frame.columns) - set(date_cols))
    for col in other_cols:
        try:
            frame[col] = frame[col].astype(float)
        except ValueError:
            frame[col] = frame[col].astype(str)


def scrape_splits(symbol: str) -> pd.DataFrame:
    session = requests.Session()
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 6.1) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/41.0.2228.0 Safari/537.36"
        ),
    }
    url = f"https://www.stocksplithistory.com/?symbol={symbol.upper()}"
    response = session.get(url, headers=headers, timeout=60)
    soup = BeautifulSoup(response.content, "html.parser")
    td_tags = soup.find_all(
        "td",
        {
            "align": "center",
            "style": "padding: 4px; border-bottom: 1px solid #CCCCCC",
        },
    )

    date_list = []
    split_list = []
    for i in range(0, len(td_tags), 2):
        date_list.append(td_tags[i].text.strip())
        split_list.append(td_tags[i + 1].text.strip())

    splits = pd.DataFrame({"Date": date_list, "Split": split_list})
    splits["Date"] = pd.to_datetime(splits["Date"])
    return splits.loc[splits["Date"] > "01/01/2000"]


def normalize_stock_splits(df: pd.DataFrame, scrape: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    i = 0
    while i < len(scrape):
        split_string = scrape["Split"].iloc[i]
        parts = split_string.split("for")
        split_ratio = int(parts[0].strip())

        split_date = pd.to_datetime(scrape["Date"].iloc[i])
        split_iso = pd.Series([split_date]).dt.isocalendar().iloc[0]
        split_year, split_week = int(split_iso["year"]), int(split_iso["week"])
        iso = df["reportedDate"].dt.isocalendar()
        mask = (iso["year"] < split_year) | (
            (iso["year"] == split_year) & (iso["week"] <= split_week)
        )
        split_df = df.loc[mask].copy()
        for col in ("1. open", "2. high", "3. low", "4. close"):
            split_df[col] = split_df[col] / split_ratio
        df.update(split_df)
        i += 1
    return df


def merge_weekly_stock(
    frame: pd.DataFrame,
    df: pd.DataFrame,
    kicker: str,
) -> pd.DataFrame:
    if frame.empty:
        raise ValueError(
            "merge_weekly_stock: fundamentals frame is empty (check Alpha Vantage cash flow / earnings data)."
        )
    if "fiscalDateEnding" not in frame.columns:
        raise KeyError(
            "Expected column 'fiscalDateEnding' in fundamentals frame for merge. "
            f"Got columns: {list(frame.columns)}"
        )
    frame = frame.sort_values(by="fiscalDateEnding").copy()
    if kicker == "TRUE":
        frame = frame.rename(columns={"fiscalDateEnding": "reportedDate"})
        frame = frame.replace("None", 0)
        frame["FreeCashFlow"] = (
            frame["operatingCashflow"] - frame["capitalExpenditures"]
        )

    new_df = pd.merge_asof(frame, df, on="reportedDate", direction="nearest")

    end_stock_date = df["reportedDate"].iloc[0]
    end_stock_val = df["4. close"].iloc[0]
    keys = list(new_df.columns)
    row = {k: (end_stock_val if k == "4. close" else None) for k in keys}
    row["reportedDate"] = end_stock_date
    return pd.concat([new_df, pd.DataFrame([row])], ignore_index=True)
