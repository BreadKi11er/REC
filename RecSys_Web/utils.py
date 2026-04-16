import ast
import glob
import html
import math
import os
import re
from typing import Any, Iterable, List

import pandas as pd


CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
JP_RE = re.compile(r"[\u3040-\u30ff]")


def normalize_column_name(name: Any) -> str:
    if name is None:
        return ""
    return (
        str(name)
        .replace("\ufeff", "")
        .replace("\u200b", "")
        .replace("\u200c", "")
        .replace("\u200d", "")
        .replace("\xa0", " ")
        .strip()
    )


def normalize_df_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [normalize_column_name(c) for c in df.columns]
    return df


def resolve_data_path(path_or_name: str, roots: Iterable[str] | None = None) -> str | None:
    raw = str(path_or_name or "").strip()
    if not raw:
        return None
    if os.path.isabs(raw) and os.path.exists(raw):
        return raw

    basename = os.path.basename(raw)
    search_roots: List[str] = []
    for item in (roots or []):
        if item and item not in search_roots:
            search_roots.append(item)
    for root in search_roots:
        for candidate in [os.path.join(root, raw), os.path.join(root, basename)]:
            if os.path.exists(candidate):
                return candidate
    lower_basename = basename.lower()
    for root in search_roots:
        if not os.path.isdir(root):
            continue
        try:
            for entry in os.listdir(root):
                if entry.lower() == lower_basename:
                    candidate = os.path.join(root, entry)
                    if os.path.exists(candidate):
                        return candidate
        except Exception:
            pass
    for root in search_roots:
        pattern = os.path.join(root, "**", basename)
        try:
            for candidate in glob.glob(pattern, recursive=True):
                if os.path.isfile(candidate) and os.path.basename(candidate).lower() == lower_basename:
                    return candidate
        except Exception:
            pass
    return None


def read_csv_local(path_or_name: str, roots: Iterable[str], required: bool = True) -> pd.DataFrame | None:
    resolved = resolve_data_path(path_or_name, roots)
    if not resolved:
        if required:
            raise FileNotFoundError(f"找不到文件: {path_or_name}")
        return None
    df = pd.read_csv(resolved, low_memory=False)
    return normalize_df_columns(df)


def safe_str(x: Any) -> str:
    try:
        if pd.isna(x):
            return ""
    except Exception:
        pass
    text = html.unescape(str(x).strip())
    if text.lower() in {"nan", "none", "null", "nat", "<na>"}:
        return ""
    return text


def safe_float(x: Any, default: float = 0.0) -> float:
    try:
        if pd.isna(x):
            return default
        value = float(x)
        if math.isnan(value):
            return default
        return value
    except Exception:
        return default


def safe_int(x: Any, default: int = 0) -> int:
    try:
        if pd.isna(x):
            return default
        return int(float(x))
    except Exception:
        return default


def clamp_limit(value: Any, default_value: int, max_value: int) -> int:
    try:
        num = int(value)
    except Exception:
        num = default_value
    return max(1, min(num, max_value))


def normalize_app_id(value: Any) -> str:
    return str(value).strip().replace(".0", "").split(".")[0]


def normalize_anime_uid(value: Any) -> str:
    return str(value).strip().replace(".0", "").split(".")[0]


def normalize_manga_uid(value: Any) -> str:
    return str(value).strip().replace(".0", "").split(".")[0]


def prefixed_manga_uid(prefix: str, value: Any) -> str:
    val = normalize_manga_uid(value)
    if not val:
        return ""
    if val.startswith("bgm_") or val.startswith("mal_"):
        return val
    return f"{prefix}_{val}"


def first_nonempty(*values: Any) -> str:
    for value in values:
        text = safe_str(value)
        if text:
            return text
    return ""


def normalize_text(text: Any) -> str:
    return re.sub(r"\s+", " ", safe_str(text)).strip()


def normalize_query(q: Any) -> str:
    return normalize_text(q).lower()


def clean_description(text: Any) -> str:
    s = normalize_text(text)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def normalize_list_text(value: Any) -> str:
    text = safe_str(value)
    if not text:
        return ""
    if text.startswith("[") and text.endswith("]"):
        try:
            parsed = ast.literal_eval(text)
            if isinstance(parsed, (list, tuple, set)):
                cleaned = [safe_str(x) for x in parsed if safe_str(x)]
                return " | ".join(cleaned)
        except Exception:
            pass
    return text


def parse_list_like(value: Any) -> list[str]:
    text = safe_str(value)
    if not text:
        return []
    if text.startswith("[") and text.endswith("]"):
        for parser in (ast.literal_eval,):
            try:
                parsed = parser(text)
                if isinstance(parsed, (list, tuple, set)):
                    return [safe_str(x) for x in parsed if safe_str(x)]
            except Exception:
                pass
    parts = re.split(r"\||,|、|，|;|/|／", text)
    return [safe_str(p) for p in parts if safe_str(p)]


def extract_year(text: Any) -> str:
    s = safe_str(text)
    if not s:
        return ""
    m = re.search(r"(19|20)\d{2}", s)
    return m.group(0) if m else ""


def contains_chinese(text: Any) -> bool:
    return bool(CJK_RE.search(safe_str(text)))


def contains_japanese(text: Any) -> bool:
    s = safe_str(text)
    return bool(JP_RE.search(s))


def should_translate_text(text: Any) -> bool:
    s = safe_str(text)
    if not s:
        return False
    if contains_chinese(s):
        return False
    return bool(re.search(r"[A-Za-z]", s) or contains_japanese(s))


def jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return 0.0 if union == 0 else inter / union
