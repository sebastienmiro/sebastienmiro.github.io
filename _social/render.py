"""Rend un carrousel HTML en PDF (format document LinkedIn) et en PNG (une image par slide).

Usage : python _social/render.py _social/<dossier>/carrousel.html
Sortie : carrousel.pdf et slides/slide-01.png ... dans le même dossier.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

W, H = 1080, 1350


def render(html_path: Path) -> None:
    html_path = html_path.resolve()
    out_dir = html_path.parent
    slides_dir = out_dir / "slides"
    slides_dir.mkdir(exist_ok=True)

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception:
            browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.goto(html_path.as_uri(), wait_until="networkidle")
        page.evaluate("document.fonts.ready")

        slides = page.locator("section.slide")
        n = slides.count()
        for i in range(n):
            slides.nth(i).screenshot(path=str(slides_dir / f"slide-{i + 1:02d}.png"))

        page.pdf(
            path=str(out_dir / "carrousel.pdf"),
            width=f"{W}px",
            height=f"{H}px",
            print_background=True,
            margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
        )
        browser.close()
    print(f"{n} slides -> {out_dir / 'carrousel.pdf'}")


if __name__ == "__main__":
    render(Path(sys.argv[1]))
