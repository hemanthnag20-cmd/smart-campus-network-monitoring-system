"""Record a short admin dashboard walkthrough using the local demo stack."""

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
VIDEO_PATH = ROOT / "docs" / "campus-nms-demo.webm"
BASE_URL = "http://localhost:8000"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--record",
        action="store_true",
        help="Save a WebM recording in docs/campus-nms-demo.webm.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=VIDEO_PATH,
        help="Output video path; defaults to docs/campus-nms-demo.webm.",
    )
    args = parser.parse_args()
    video_path = args.output.resolve()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=False)
        context_options = {
            "viewport": {"width": 1280, "height": 800},
        }
        if args.record:
            context_options["record_video_dir"] = str(video_path.parent)
            context_options["record_video_size"] = {"width": 1280, "height": 800}

        context = browser.new_context(**context_options)
        page = context.new_page()
        try:
            page.goto(BASE_URL, wait_until="networkidle")
            if page.evaluate("document.visibilityState") != "visible":
                raise RuntimeError("The browser page is not visible.")

            page.locator('input[name="username"]').fill("admin")
            page.locator('input[name="password"]').fill("admin123")
            page.get_by_role("button", name="Login").click()
            page.get_by_role(
                "heading", name="Campus Network Monitoring Dashboard"
            ).wait_for()

            online_count = page.locator("#onlineCount")
            page.wait_for_function(
                "() => document.querySelector('#onlineCount')?.textContent !== 'Loading...'"
            )
            device_rows = page.locator("#inventoryTable tr")
            device_rows.first.wait_for()
            if device_rows.count() != 4:
                raise AssertionError(
                    f"Expected four catalog devices, found {device_rows.count()}."
                )
            if not online_count.inner_text().strip().isdigit():
                raise AssertionError("The online device summary did not load.")

            page.wait_for_timeout(1800)
            page.locator("#inventoryTable").scroll_into_view_if_needed()
            page.wait_for_timeout(1800)
            page.locator("#alertTable").scroll_into_view_if_needed()
            page.wait_for_timeout(1800)

            if args.record:
                print(f"Recorded admin dashboard demo: {video_path}")
            else:
                print(
                    "Dry run passed: admin login, summary metrics, and all four "
                    "inventory rows loaded."
                )
        finally:
            context.close()
            browser.close()

        if args.record:
            recordings = sorted(
                video_path.parent.glob("*.webm"),
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )
            if not recordings:
                raise FileNotFoundError("Playwright did not produce a WebM recording.")
            if recordings[0] != video_path:
                recordings[0].replace(video_path)


if __name__ == "__main__":
    main()
