"""Check every page of the built site for accessibility, in a browser.

Run ``mkdocs build``, then ``python -m checks.accessibility site``. Every page is opened in
light and dark mode, on a wide and on a narrow screen. Two checks run on it:

1. axe-core, with its rules for WCAG 2.2 level AA.
2. The contrast of all text, as people with three kinds of colour blindness see it. axe-core
   only checks typical vision.

The environment variable ``CHROMIUM`` can name the browser to use.
"""

import functools
import itertools
import os
import sys
import threading
from collections.abc import Sequence
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, NamedTuple

from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Browser, Page, sync_playwright

from checks.colour import VISIONS, contrast, linear, seen

SCHEMES: tuple[str, ...] = ("default", "slate")  # Material's light and dark.
WIDTHS: tuple[int, ...] = (1280, 390)
TAGS: list[str] = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]

# For each element that holds text: its colour, and the colour behind it. The browser mixes
# see-through colours, by painting them on a canvas from the back to the front.
TEXT_COLOURS: str = """() => {
  const canvas = document.createElement("canvas").getContext("2d", {willReadFrequently: true});
  const mix = colours => {
    canvas.fillStyle = "#fff";
    canvas.fillRect(0, 0, 1, 1);
    for (const colour of colours) { canvas.fillStyle = colour; canvas.fillRect(0, 0, 1, 1); }
    return Array.from(canvas.getImageData(0, 0, 1, 1).data.slice(0, 3));
  };
  const found = [];
  for (const element of document.body.querySelectorAll("*")) {
    const text = Array.from(element.childNodes)
      .filter(node => node.nodeType === Node.TEXT_NODE)
      .map(node => node.textContent.trim()).join(" ").trim();
    const shown = element.checkVisibility({checkOpacity: true, checkVisibilityCSS: true});
    if (!text || !shown || element.closest("svg, mjx-container, script, style")) continue;
    const box = element.getBoundingClientRect();
    if (box.width < 2 || box.height < 2 || box.right <= 0 || box.left >= innerWidth) continue;
    const behind = [];
    for (let at = element; at; at = at.parentElement) {
      behind.unshift(getComputedStyle(at).backgroundColor);
    }
    const style = getComputedStyle(element);
    const size = parseFloat(style.fontSize);
    found.push({
      text: text.slice(0, 40),
      front: mix([...behind, style.color]),
      back: mix(behind),
      large: size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700),
    });
  }
  return found;
}"""


class Problem(NamedTuple):
    """Something wrong on a page."""

    where: str
    what: str


class _Quiet(SimpleHTTPRequestHandler):
    """Serve files without a line of log for each."""

    def log_message(self, format: str, *args: object) -> None:  # noqa: D102
        pass


def check(page: Page, where: str) -> list[Problem]:
    """Run both checks on an open page."""
    found: list[Problem] = []
    results: dict[str, Any] = (
        Axe().run(page, options={"runOnly": {"type": "tag", "values": TAGS}}).response
    )
    for violation in results["violations"]:
        node: dict[str, Any]
        for node in violation["nodes"]:
            found.append(
                Problem(where, f"{violation['id']}: {violation['help']}: {node['html'][:120]}")
            )
    item: dict[str, Any]
    for item in page.evaluate(TEXT_COLOURS):
        minimum: float = 3.0 if item["large"] else 4.5
        for vision in VISIONS:
            ratio: float = contrast(
                seen(linear(item["front"]), vision), seen(linear(item["back"]), vision)
            )
            if ratio < minimum:
                found.append(
                    Problem(
                        where,
                        f"contrast {ratio:.2f} < {minimum} with {vision}: {item['text']!r} "
                        f"{item['front']} on {item['back']}",
                    )
                )
    return found


def main(arguments: Sequence[str]) -> int:
    """Check the site in the folder named first. Return 1 if something is wrong."""
    site: Path = Path(arguments[0] if arguments else "site")
    pages: list[str] = sorted(
        path.parent.relative_to(site).as_posix() for path in site.rglob("index.html")
    )
    if not pages:
        print(f"No pages in {site}. Run `mkdocs build` first.")
        return 1
    server: ThreadingHTTPServer = ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(_Quiet, directory=str(site))
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    found: list[Problem] = []
    with sync_playwright() as playwright:
        browser: Browser = playwright.chromium.launch(
            executable_path=os.environ.get("CHROMIUM")
        )
        for width, scheme in itertools.product(WIDTHS, SCHEMES):
            page: Page = browser.new_page(
                viewport={"width": width, "height": 900}, reduced_motion="reduce"
            )
            for name in pages:
                address: str = "" if name == "." else f"{name}/"
                page.goto(f"http://127.0.0.1:{server.server_port}/{address}")
                page.wait_for_load_state("networkidle")
                page.evaluate(
                    "scheme => document.body.setAttribute('data-md-color-scheme', scheme)",
                    scheme,
                )
                page.wait_for_timeout(500)  # Colours fade from one scheme to the other.
                found += check(page, f"/{address} ({scheme}, {width} wide)")
            page.close()
        browser.close()
    server.shutdown()
    for problem in found:
        print(f"{problem.where}: {problem.what}")
    print(f"{len(found)} problems on {len(pages)} pages.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
