"""Run the portfolio's local page and browser smoke check."""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent.parent
WIDGET_URL = "https://chat-bot-widget-two.vercel.app/widget.js"
# Same hooks as the real widget: a [data-widgetai] host with an open shadow root.
WIDGET_STUB = """
const host = document.createElement('div');
host.dataset.widgetai = '';
host.attachShadow({ mode: 'open' }).innerHTML =
  '<button class="launcher" aria-expanded="false">Chat</button><form class="form"><input class="input"></form><p class="asked"></p>';
const root = host.shadowRoot, launcher = root.querySelector('.launcher');
launcher.onclick = () => launcher.setAttribute('aria-expanded', launcher.getAttribute('aria-expanded') !== 'true');
root.querySelector('.form').onsubmit = event => {
  event.preventDefault();
  root.querySelector('.asked').textContent = root.querySelector('.input').value;
};
document.body.append(host);
"""


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, format, *args):
        pass


def need(ok, problem):
    if not ok:
        raise RuntimeError(problem)


def check(browser, url, width):
    page = browser.new_page(viewport={"width": width, "height": 812})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
    page.route(WIDGET_URL, lambda route: route.fulfill(status=200, content_type="application/javascript", body=WIDGET_STUB))

    response = page.goto(url, wait_until="networkidle")
    need(response and response.status == 200, "page did not return HTTP 200")
    need(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"page scrolls sideways at {width}px")

    for number, answer in enumerate(("projects", "sell", "jobs", "story"), 1):
        page.locator(f"#t{number}").click()
        shown = page.locator(".panel:visible").evaluate_all("panels => panels.map(panel => panel.id)")
        need(shown == [answer], f"question {number} shows {shown}")

    page.evaluate("location.hash = '#jobs'")
    page.wait_for_selector("#jobs", timeout=3000)
    need(page.locator("#projects").is_hidden(), "a link to one answer does not open it")

    need(page.locator(".menu").is_visible() == (width < 640), f"menu button is wrong at {width}px")
    if width < 640:
        page.locator(".menu").click()
    page.locator('.nav a[href="#projects"]').click()
    need(page.locator("#projects").is_visible(), "Projects link does not show the projects")

    page.locator(".ask input").fill("Do you speak German?")
    page.locator(".ask button").click()
    need(page.locator(".asked").inner_text() == "Do you speak German?", "question does not reach the chat")
    need(page.locator(".launcher").get_attribute("aria-expanded") == "true", "chat does not open")

    links = page.locator("a").evaluate_all("links => links.map(link => link.getAttribute('href'))")
    need("mailto:nimobenne@gmail.com" in links, "email link is missing")
    need(any("subject=Resume" in link for link in links), "resume link is missing")
    need(not errors, "browser console errors: " + "; ".join(errors))
    page.close()


def check_work(browser, url, width):
    page = browser.new_page(viewport={"width": width, "height": 812})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route(WIDGET_URL, lambda route: route.fulfill(status=200, content_type="application/javascript", body=WIDGET_STUB))
    page.goto(url, wait_until="networkidle")
    for number in range(1, 6):
        card = page.locator(f".card.c{number}")
        target = card.get_attribute("href")
        card.click()
        page.wait_for_url(f"**/{target}")
        need(page.locator("#" + target.split("#")[1]).is_visible(), f"card {number} opens nothing")
        need(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"projects page scrolls sideways at {width}px")
        page.wait_for_load_state("networkidle")
        page.go_back(wait_until="networkidle")
    page.goto(url + "work.html", wait_until="networkidle")
    if width < 640:
        page.locator(".menu").click()
    page.locator('.nav a[href="index.html#experience"]').click()
    page.wait_for_url("**/index.html#experience")
    need(not errors, "projects page errors: " + "; ".join(errors))
    page.close()


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            for width in (375, 1440):
                check(browser, f"http://127.0.0.1:{server.server_port}/", width)
                check_work(browser, f"http://127.0.0.1:{server.server_port}/", width)
            browser.close()
        print("PASS at 375px and 1440px: page loads, 4 questions switch, links to one answer open it, menu works, a typed question reaches the chat (local stub), email and resume links found, 5 cards open the projects page and its menu leads back, console clean")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
