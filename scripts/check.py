"""Run the portfolio's local page and browser smoke check."""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent.parent
WIDGET_URL = "https://chat-bot-widget-two.vercel.app/widget.js"
MOTION_URL = "https://cdn.jsdelivr.net/npm/motion@15.0.3/+esm"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, format, *args):
        pass


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    base_url = f"http://127.0.0.1:{server.server_port}"

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on(
                "console",
                lambda message: errors.append(message.text)
                if message.type == "error"
                else None,
            )

            page.route(
                MOTION_URL,
                lambda route: route.fulfill(
                    status=200,
                    content_type="application/javascript",
                    body="export const animate=()=>{}; export const inView=()=>{}; export const scroll=()=>{}; export const stagger=()=>{};",
                ),
            )
            page.route(
                WIDGET_URL,
                lambda route: route.fulfill(
                    status=200,
                    content_type="application/javascript",
                    body="""
                    const button = document.createElement('button');
                    button.textContent = document.currentScript?.dataset.label || 'Ask about my work';
                    button.id = 'check-chat-button';
                    button.onclick = () => {
                      const panel = document.createElement('div');
                      panel.id = 'check-chat-panel';
                      panel.textContent = 'Chat';
                      document.body.append(panel);
                    };
                    document.body.append(button);
                    """,
                ),
            )

            response = page.goto(base_url + "/", wait_until="networkidle")
            if response is None or response.status != 200:
                raise RuntimeError("page did not return HTTP 200")
            page.wait_for_selector("#check-chat-button")
            page.locator("#check-chat-button").click()
            page.wait_for_selector("#check-chat-panel")

            links = page.locator('a[href^="mailto:"]').evaluate_all(
                "links => links.map(link => link.getAttribute('href'))"
            )
            if not links or not any("subject=Resume" in link for link in links):
                raise RuntimeError("mailto or resume link is missing")
            if errors:
                raise RuntimeError("browser console errors: " + "; ".join(errors))

            print("PASS: page HTTP 200; widget.js HTTP 200 (local stub); chat opens; mailto/resume links found; browser console clean")
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
