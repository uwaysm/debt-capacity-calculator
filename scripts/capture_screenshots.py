"""Capture the sample dashboard, annual headroom and stress tests at a Streamlit URL."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

IMAGES = Path(__file__).resolve().parents[1] / "docs/img"
SIZE = {"width": 1600, "height": 1000}


def active_table(page: Page) -> Locator:
    """Streamlit keeps the two inactive tab panels mounted."""
    return page.locator('[data-testid="stDataFrame"]:visible')


def wait_for_panel(page: Page, name: str) -> None:
    """Wait for the selected panel, including its canvas and any Plotly traces."""
    from playwright.sync_api import expect

    expect(page.get_by_role("tab", name=name, exact=True)).to_have_attribute(
        "aria-selected", "true", timeout=30_000
    )
    active_table(page).locator("canvas:visible").first.wait_for()
    if name == "Covenant headroom":
        page.get_by_test_id("stTabs").locator(".scatterlayer path.point").first.wait_for()
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(400)  # Allow the grid to measure its columns and paint.


def open_sample(page: Page, url: str) -> None:
    """A fresh session loads the fictional acquisition automatically."""
    from playwright.sync_api import expect

    page.goto(url, wait_until="domcontentloaded")
    main = page.get_by_test_id("stMain")
    main.get_by_text("Riverton Freight Solutions", exact=False).first.wait_for()
    expect(main.get_by_test_id("stMetricValue").first).to_have_text("A$4,436,344")
    main.locator(".barlayer .point path").nth(2).wait_for()
    main.locator(".scatterlayer path.point").first.wait_for()
    wait_for_panel(page, "Repayment schedule")


def capture(page: Page, url: str) -> None:
    """Frame each selected tab without clipping the last row."""
    IMAGES.mkdir(parents=True, exist_ok=True)
    open_sample(page, url)
    main = page.get_by_test_id("stMain")
    for name, stem in (
        ("Repayment schedule", "dashboard"),
        ("Covenant headroom", "detail"),
        ("Stress tests", "stress"),
    ):
        if stem != "dashboard":
            page.get_by_role("tab", name=name, exact=True).click()
            wait_for_panel(page, name)
        page.mouse.move(0, 0)
        if stem == "detail":
            # Fit the annual table and its graph below the summary metrics.
            style = page.add_style_tag(content="""
                .stHorizontalBlock:has([data-testid="stPlotlyChart"]) {
                    display: none;
                }
            """)
        main.evaluate("el => el.scrollTop = 0")
        page.wait_for_timeout(400)
        last = page.get_by_test_id("stTabs") if stem == "detail" else active_table(page)
        bottom = last.evaluate("el => el.getBoundingClientRect().bottom")
        if bottom > SIZE["height"] - 12:
            main.evaluate("(el, y) => el.scrollTop = y", bottom - SIZE["height"] + 12)
            page.wait_for_timeout(200)
        path = IMAGES / f"{stem}.png"
        page.screenshot(path=path, animations="disabled")
        print(path)
        if stem == "detail":
            style.evaluate("el => el.remove()")
            main.locator(".barlayer .point path").first.wait_for()


def main() -> None:
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", help="Running app URL")
    parser.add_argument("--url", dest="app_url", help="Alternative to the positional URL")
    args = parser.parse_args()
    with sync_playwright() as api:
        browser = api.chromium.launch()
        try:
            page = browser.new_page(viewport=SIZE, device_scale_factor=1)
            capture(page, args.app_url or args.url or "http://127.0.0.1:8501")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
