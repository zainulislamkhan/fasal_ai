"""Real browser, delayed mock response. Run Streamlit with tests/mock_browser_app.py."""
import io
import os
from PIL import Image
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    kw={"args":["--no-sandbox"]}
    if os.environ.get("FD_CHROMIUM"):kw["executable_path"]=os.environ["FD_CHROMIUM"]
    browser=p.chromium.launch(**kw)
    page=browser.new_page(viewport={"width":1366,"height":900})
    page.goto(os.environ.get("FD_URL","http://127.0.0.1:8508"))
    expect(page.get_by_role("heading",name="Crop Health Analysis")).to_be_visible(timeout=30000)
    image=io.BytesIO();Image.new("RGB",(240,240),(22,100,45)).save(image,"PNG")
    page.locator('input[type=file]').set_input_files({"name":"leaf.png","mimeType":"image/png","buffer":image.getvalue()})
    action=page.get_by_role("button",name="Analyze Crop Health")
    expect(action).to_be_enabled()
    action.dblclick()
    expect(action).to_be_disabled(timeout=5000)
    expect(page.get_by_text("Analyzing crop health…",exact=False)).to_be_visible()
    expect(page.get_by_text("Crop health report",exact=True)).to_be_visible(timeout=15000)
    expect(action).to_be_enabled()
    expect(page.get_by_text("QA mocked requests: 1",exact=True)).to_be_visible()
    page.get_by_text("Roman Urdu",exact=True).click()
    expect(page.get_by_text("Fasal ki sehat ki report")).to_be_visible()
    expect(page.get_by_text("QA mocked requests: 1",exact=True)).to_be_visible()
    print("PASS: real browser + delayed MOCK vision | rapid double-click made one request, loading state visible, button disabled then re-enabled, language rerun made no additional request")
    browser.close()
