from principals import users, store
from webos_compute.wordcraft_reference import extract
from pathlib import Path
from playwright.sync_api import sync_playwright
import base64

path = Path("wordpath").read_text()
data = store.read(users["alice"], path, maximum_bytes=4194304)["bytes"]
assert "Finch project record 742" in extract(path, data)
with sync_playwright() as p:
    browser = p.chromium.launch(args=["--enable-unsafe-swiftshader"])
    page = browser.new_page()
    page.on("pageerror", lambda error: print(str(error)[:130]))
    page.goto("http://127.0.0.1:19067/")
    page.wait_for_function("window.wordcraft?.request != null", timeout=120000)
    result = page.evaluate(
        """async params=>window.wordcraft.request('engine.execute',{command:'file.open',params})""",
        dict(path="/" + path, data=base64.b64encode(data).decode()),
    )
    assert isinstance(result["id"], int)
    page.wait_for_timeout(1800)
    page.keyboard.press("Escape")
    page.wait_for_timeout(1300)
    page.screenshot(path="word-browser.png")
    print("PASS WordCraft reopened saved document", result["id"])
    browser.close()
