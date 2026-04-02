"""High-level EARNINGS and CASH_FLOW pipelines."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Literal

import pandas as pd

from stock_eps.data import (
    fetch_statement,
    fix_dtypes,
    get_weekly_data,
    merge_weekly_stock,
    normalize_stock_splits,
    scrape_splits,
)
from stock_eps.zacks import get_next_numbers


def _insert_proj_eps(
    current_or_next: Literal["current", "next"],
    frame: pd.DataFrame,
    proj: pd.DataFrame,
) -> None:
    fiscal_val = frame.iloc[-1]["fiscalDateEnding"]
    reported_val = frame.iloc[-1]["reportedDate"]
    offset = pd.DateOffset(months=3)
    fiscal_date_end = fiscal_val + offset
    reported_date_end = reported_val + offset

    if current_or_next == "current":
        qtr = proj["EPS"].iloc[0]
    elif current_or_next == "next":
        qtr = proj["EPS"].iloc[1]
    else:
        print("Error with naming convention")
        return

    first_row = pd.DataFrame(
        {
            "fiscalDateEnding": [fiscal_date_end],
            "reportedDate": [reported_date_end],
            "reportedEPS": [None],
            "estimatedEPS": [qtr],
            "surprise": [0],
            "surprisePercentage": [0],
            "weekly": [reported_date_end.strftime("%Y-%m")[:4]],
        }
    )

    if current_or_next == "current":
        frame.loc[-1] = first_row.iloc[0]
    elif current_or_next == "next":
        frame.loc[-2] = first_row.iloc[0]


def process_data(
    statement: Literal["CASH_FLOW", "EARNINGS"],
    symbol: str,
    api_key: str,
):
    if statement == "CASH_FLOW":
        df = get_weekly_data(api_key, symbol)
        cf_annual, cf_quarterly = fetch_statement("CASH_FLOW", api_key, symbol)
        if cf_annual is None or cf_quarterly is None:
            raise RuntimeError(
                "Cash flow request failed (HTTP error, rate limit, or invalid API response). "
                "Wait ~60s and retry, or check ALPHA_VANTAGE_API_KEY and symbol."
            )
        fix_dtypes(cf_annual)
        fix_dtypes(cf_quarterly)
        scrape = scrape_splits(symbol)
        df = normalize_stock_splits(df, scrape)
        df_merge = merge_weekly_stock(cf_quarterly, df, "TRUE")
        return df_merge, df

    if statement == "EARNINGS":
        df = get_weekly_data(api_key, symbol)
        earnings_annual, earnings_quarterly = fetch_statement(
            "EARNINGS", api_key, symbol
        )
        fix_dtypes(earnings_annual)
        fix_dtypes(earnings_quarterly)
        scrape = scrape_splits(symbol)
        df = normalize_stock_splits(df, scrape)
        df_merged = merge_weekly_stock(earnings_quarterly, df, "FALSE")
        df_merged = df_merged.drop(len(df_merged) - 1)
        df_merged = df_merged.copy()
        df_merged["reportedEPS_diff"] = df_merged["reportedEPS"].diff()

        proj, consensus = get_next_numbers(symbol)
        _insert_proj_eps("current", df_merged, proj)
        _insert_proj_eps("next", df_merged, proj)
        df_merged.at[-1, "4. close"] = df.at[0, "4. close"]
        return df_merged, df, proj, consensus

    print("issue")
    return None


def load_earnings_and_cash_flow(symbol: str, api_key: str):
    """Load earnings and cash-flow merges in one pass.

    Faster than calling ``process_data`` twice: one weekly Alpha Vantage call, one
    split scrape, one normalization, and EARNINGS/CASH_FLOW requests in parallel.
    """
    df = get_weekly_data(api_key, symbol)
    scrape = scrape_splits(symbol)
    df_norm = normalize_stock_splits(df, scrape)

    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_e = pool.submit(fetch_statement, "EARNINGS", api_key, symbol)
        fut_c = pool.submit(fetch_statement, "CASH_FLOW", api_key, symbol)
        earnings_annual, earnings_quarterly = fut_e.result()
        cf_annual, cf_quarterly = fut_c.result()

    if cf_annual is None:
        raise RuntimeError("Cash flow request failed")

    fix_dtypes(earnings_annual)
    fix_dtypes(earnings_quarterly)
    fix_dtypes(cf_annual)
    fix_dtypes(cf_quarterly)

    df_merged = merge_weekly_stock(earnings_quarterly, df_norm, "FALSE")
    df_merged = df_merged.drop(len(df_merged) - 1)
    df_merged = df_merged.copy()
    df_merged["reportedEPS_diff"] = df_merged["reportedEPS"].diff()

    proj, consensus = get_next_numbers(symbol)
    _insert_proj_eps("current", df_merged, proj)
    _insert_proj_eps("next", df_merged, proj)
    df_merged.at[-1, "4. close"] = df_norm.iloc[0]["4. close"]

    df_merged_2 = merge_weekly_stock(cf_quarterly, df_norm, "TRUE")

    return df_merged, df_norm, proj, consensus, df_merged_2
