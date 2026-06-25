import json
from pathlib import Path
from typing import Any, Dict

import pandas as pd


def ensure_directory(path: str | Path) -> Path:
    """
    Create directory if it does not exist and return Path object.
    """
    path_obj = Path(path)
    path_obj.mkdir(parents=True, exist_ok=True)
    return path_obj


def save_dataframe(df: pd.DataFrame, path: str | Path) -> None:
    """
    Persist dataframe to CSV with UTF-8 encoding.
    """
    ensure_directory(Path(path).parent)
    df.to_csv(path, index=False)


def load_json(path: str | Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def save_json(payload: Dict[str, Any], path: str | Path) -> None:
    ensure_directory(Path(path).parent)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)

