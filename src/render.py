"""Package the dashboard as a single HTML file requiring no external services."""

import base64
import json
from pathlib import Path

import pandas as pd


def main():
    src = Path("src")
    template = (src / "index.html").read_text(encoding="utf8")
    css = (src / "style.css").read_text(encoding="utf8")
    licenses = []
    for name, token in [("dm-sans", "__SANS__"), ("source-serif-4", "__SERIF__")]:
        font = src / "fonts" / name
        css = css.replace(
            token, base64.b64encode(font.with_suffix(".woff2").read_bytes()).decode()
        )
        licenses.append(font.with_suffix(".txt").read_text(encoding="utf8"))
    data = {
        k: pd.read_csv(f"outputs/{k}.csv").to_dict(orient="records")
        for k in ["policies", "balance", "experiment"]
    }
    html = template.replace("__CSS__", css).replace("__LICENSES__", "\n".join(licenses))
    html = html.replace("__DATA__", json.dumps(data, allow_nan=False)).replace(
        "__JS__", (src / "app.js").read_text(encoding="utf8")
    )
    Path("index.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    main()
