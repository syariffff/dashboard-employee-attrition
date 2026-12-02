"""Read and cache cleaned CSV snapshots."""

from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

from .data_cleaning import clean


@st.cache_data(show_spinner=False, max_entries=8)
def _load_snapshot(data: bytes) -> tuple[pd.DataFrame, dict]:
    return clean(pd.read_csv(BytesIO(data)))


def load(path: Path) -> tuple[pd.DataFrame, dict]:
    """Cache parsing and cleaning by file contents, not just by path."""
    return _load_snapshot(Path(path).read_bytes())
