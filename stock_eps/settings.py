"""Notebook / library defaults: pandas options, warnings."""

import os
import warnings
from pathlib import Path

import pandas as pd


def _load_dotenv() -> None:
    """Load ``.env`` from project root (parent of ``stock_eps``) or current working directory."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    for base in (
        Path(__file__).resolve().parent.parent,
        Path.cwd(),
    ):
        env_file = base / ".env"
        if env_file.is_file():
            load_dotenv(env_file)
            break


def configure_notebook() -> None:
    _load_dotenv()
    warnings.simplefilter("ignore")
    pd.options.mode.chained_assignment = None
    pd.set_option("display.max_columns", 50)


def get_api_key() -> str:
    """Read Alpha Vantage key from env ``ALPHA_VANTAGE_API_KEY`` or prompt once."""
    _load_dotenv()
    key = os.environ.get("ALPHA_VANTAGE_API_KEY", "").strip()
    if not key:
        print(
            "No ALPHA_VANTAGE_API_KEY in the environment. You will be prompted below.",
            flush=True,
        )
        key = input("Alpha Vantage API key: ").strip()
    return key
