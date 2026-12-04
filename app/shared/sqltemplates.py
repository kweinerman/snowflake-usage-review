"""Render the shared usage SQL templates. Used by the Streamlit app and the Cortex Code skill."""

import argparse
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parent / "sql"


def _quote_list(names):
    return ", ".join("'" + n.replace("'", "''") + "'" for n in names) or "''"


def load(name, start, end, warehouses=(), top_n=7):
    text = (SQL_DIR / f"{name}.sql").read_text()
    return (
        text.replace("{{start}}", start)
        .replace("{{end}}", end)
        .replace("{{warehouses}}", _quote_list(warehouses))
        .replace("{{top_n}}", str(int(top_n)))
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Print a rendered usage SQL template.")
    ap.add_argument("name", help="template name without .sql, e.g. top_warehouses")
    ap.add_argument("--start", required=True, help="window start, 'YYYY-MM-DD HH:MM:SS'")
    ap.add_argument("--end", required=True, help="window end, 'YYYY-MM-DD HH:MM:SS'")
    ap.add_argument("--warehouses", nargs="*", default=[])
    ap.add_argument("--top-n", type=int, default=7)
    args = ap.parse_args()
    print(load(args.name, args.start, args.end, args.warehouses, args.top_n))
