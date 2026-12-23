"""Check the local dashboard or an explicitly supplied public deployment."""

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    t = b.new_page(viewport={"width": 1380, "height": 875})
    errors = []
    t.on("pageerror", lambda e: errors.append(str(e)))
    t.goto(sys.argv[1] if len(sys.argv) > 1 else Path("index.html").resolve().as_uri())
    t.evaluate("document.fonts.ready")
    for name in ["strategy", "economics", "design", "audit"]:
        t.click("#" + name + "Btn")
        t.screenshot(path="docs/" + name + ".png", full_page=True)
        with t.expect_download() as saved:
            t.click("#export")
        assert (
            len(saved.value.path().read_text().splitlines())
            == {"strategy": 61, "economics": 61, "design": 2, "audit": 5}[name]
        )
    t.click("#strategyBtn")
    for m in ["adjusted", "conversions", "visits"]:
        t.select_option("#metric", m)
        for reach in range(5, 101, 5):
            t.fill("#reach", str(reach))
            assert f"{reach}%" in t.locator("#comparison").inner_text()
            assert not any(
                v in t.locator("#strategy").inner_html()
                for v in ["NaN", "undefined", "Infinity"]
            )
        assert "full audience" in t.locator("#finding").inner_text()
    t.click("#reset")
    assert "16.4" in t.locator("#finding").inner_text()
    t.click('[data-reach="40"]')
    assert t.input_value("#reach") == "40"
    t.click("#economicsBtn")
    t.click('[data-cost="100"][data-depth="20"]')
    assert "$1,702" in t.locator("#money").inner_text()
    t.fill("#margin", "5")
    assert "−$1,537" in t.locator("#money").inner_text()
    t.click("#designBtn")
    assert "2,425,608" in t.locator("#size").inner_text()
    t.fill("#gain", "40")
    assert "625,900" in t.locator("#size").inner_text()
    t.click("#auditBtn")
    assert "13,979,592" in t.locator("#stats").inner_text()
    t.click("#reset")
    for width in [360, 390, 768, 1240, 1440]:
        t.set_viewport_size({"width": width, "height": 900})
        for name in ["strategy", "economics", "design", "audit"]:
            t.click("#" + name + "Btn")
            assert t.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width,
                name,
            )
    assert not errors, errors
    print(
        "60 strategy states, four CSV exports, 20 viewport checks and interactive controls passed."
    )
    b.close()
