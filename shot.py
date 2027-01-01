import sys, json
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1100, "height": 720}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
    pg.goto("file:///home/claude/bs/index.html"); pg.wait_for_timeout(800)
    box = pg.locator("#c").bounding_box()
    pg.mouse.click(box["x"] + box["width"] * 0.55, box["y"] + box["height"] * 0.45); pg.wait_for_timeout(300)
    pg.screenshot(path="viewer_default.png")
    pg.select_option("#nx", "2"); pg.select_option("#ny", "2"); pg.wait_for_timeout(400); pg.screenshot(path="viewer_2x2.png")
    print("cov text:", pg.inner_text("#cov"), "| readout:", pg.inner_text("#readout")[:120].replace("\n", " "), "| errors:", errs)
    b.close()
