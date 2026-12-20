"""Optional real-browser QA: pip install playwright; playwright install chromium.

Run alongside streamlit run main.py --server.port 8502. FD_CHROMIUM can point to
an existing browser executable. These checks use offline sample reports and
upload files only; they never require API credentials.
"""
import io
import os
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright, expect

URL = os.environ.get("FD_URL", "http://127.0.0.1:8502")
ARTIFACTS = Path(os.environ.get("FD_ARTIFACTS", "artifacts"))
ARTIFACTS.mkdir(exist_ok=True)


def theme(page, name):
    page.get_by_role("button",name="Main menu").click()
    page.get_by_test_id("stMainMenuItem-theme-"+name).click()
    page.keyboard.press("Escape")


def assert_color(page, expected):
    expect(page.get_by_test_id("stApp")).to_have_css("background-color",expected)


def no_overflow(page):
    dims = page.evaluate('''()=>({w:innerWidth,doc:document.documentElement.scrollWidth,
      main:document.querySelector('[data-testid="stMain"]').scrollWidth,
      mainClient:document.querySelector('[data-testid="stMain"]').clientWidth})''')
    assert dims["doc"] <= dims["w"]+1 and dims["main"] <= dims["mainClient"]+1,dims


def column_layout(page, selector, stacked):
    columns=page.locator(selector).first.locator('[data-testid="stColumn"]')
    a,b=columns.nth(0).bounding_box(),columns.nth(1).bounding_box()
    assert a and b
    if stacked:
        assert abs(a["x"]-b["x"])<5 and b["y"]>a["y"]+a["height"]-2,(a,b)
    else:
        assert b["x"]>a["x"]+a["width"]-2,(a,b)


def select_sample(page, label):
    page.get_by_text("Sample Image",exact=True).click()
    expect(page.get_by_text("Choose a sample image",exact=True)).to_be_visible()
    page.locator(".st-key-fd_mode_selector").get_by_role("combobox").click()
    page.get_by_role("option",name=label,exact=True).click()
    expect(page.get_by_text("Offline example",exact=True)).to_be_visible()


def main():
    with sync_playwright() as p:
        kw={"args":["--no-sandbox"]}
        if os.environ.get("FD_CHROMIUM"):kw["executable_path"]=os.environ["FD_CHROMIUM"]
        browser=p.chromium.launch(**kw)
        ctx=browser.new_context(viewport={"width":1366,"height":900},color_scheme="light",accept_downloads=True)
        page=ctx.new_page(); page.goto(URL)
        expect(page.get_by_role("heading",name="Crop Health Analysis")).to_be_visible(timeout=30000)
        action=page.get_by_role("button",name="Analyze Crop Health")
        expect(action).to_be_disabled()
        theme(page,"Light"); assert_color(page,"rgb(245, 247, 242)")
        expect(page.get_by_text("No photo yet",exact=True)).to_be_visible()
        column_layout(page,".st-key-fd_leaf_panel",False)
        column_layout(page,".st-key-fd_context",False)
        # Both real crop card photos are present and different.
        wheat=page.locator('.st-key-fd_crop [role=radiogroup] label').nth(0)
        tomato=page.locator('.st-key-fd_crop [role=radiogroup] label').nth(1)
        backgrounds=[el.evaluate("(e) => getComputedStyle(e,'::before').backgroundImage") for el in (wheat,tomato)]
        assert all("data:image/jpeg" in bg for bg in backgrounds) and backgrounds[0]!=backgrounds[1]
        page.screenshot(path=str(ARTIFACTS/"desktop-light.png"),full_page=True)
        # Wrong file contents must not become a valid upload even with a JPG suffix.
        file=page.locator('input[type=file]')
        file.set_input_files({"name":"invalid.jpg","mimeType":"image/jpeg","buffer":b"not an image"})
        expect(page.get_by_text("Preview unavailable",exact=True)).to_be_visible()
        expect(action).to_be_disabled()
        img=io.BytesIO(); Image.new("RGB",(220,540),(34,115,60)).save(img,"PNG")
        file.set_input_files({"name":"leaf.png","mimeType":"image/png","buffer":img.getvalue()})
        expect(page.get_by_text("Photo ready for analysis",exact=False)).to_be_visible()
        expect(action).to_be_enabled()
        preview=page.locator('.st-key-fd_photo_preview img')
        expect(preview).to_have_css("object-fit","contain")
        assert preview.evaluate("(el)=>el.naturalHeight>el.naturalWidth")
        tomato.click()
        expect(tomato.locator("input")).to_be_checked()
        page.get_by_text("Coordinates",exact=True).click()
        expect(page.get_by_text("Latitude",exact=True)).to_be_visible()
        theme(page,"Dark"); assert_color(page,"rgb(11, 20, 16)")
        expect(page.get_by_text("Photo ready for analysis",exact=False)).to_be_visible()
        expect(tomato.locator("input")).to_be_checked()
        page.screenshot(path=str(ARTIFACTS/"desktop-dark-upload.png"),full_page=True)
        # Switch mode and restore the actual file, crop and location.
        select_sample(page,"Tomato early blight")
        expect(page.locator(".st-key-fd_live_uploader")).not_to_be_visible()
        expect(page.get_by_text("Fixed sample location; no live weather lookup.",exact=True)).to_be_visible()
        action.click()
        expect(page.get_by_text("Crop health report",exact=True)).to_be_visible(timeout=15000)
        expect(page.get_by_text("Insufficient information to assess spraying conditions",exact=True)).to_be_visible()
        expect(action).to_be_enabled()
        assert_color(page,"rgb(11, 20, 16)")
        theme(page,"Light");assert_color(page,"rgb(245, 247, 242)")
        with page.expect_download() as download:
            page.get_by_text("Copy or save summary",exact=True).click()
            page.get_by_role("button",name="Save text summary").click()
        assert download.value.suggested_filename=="fasal-dost-summary.txt"
        page.get_by_text("Roman Urdu",exact=True).click()
        expect(page.get_by_text("Fasal ki sehat ki report")).to_be_visible()
        page.get_by_text("English",exact=True).click()
        page.get_by_text("Live Photo",exact=True).click()
        expect(page.get_by_text("Photo ready for analysis",exact=False)).to_be_visible()
        expect(tomato.locator("input")).to_be_checked()
        expect(page.get_by_text("Latitude",exact=True)).to_be_visible()
        expect(action).to_be_enabled()
        expect(page.get_by_text("Crop health report",exact=True)).not_to_be_visible()
        # Browser theme preference persists across refresh. Session upload need not survive browser reload.
        theme(page,"Dark"); assert_color(page,"rgb(11, 20, 16)"); page.reload()
        expect(page.get_by_role("heading",name="Crop Health Analysis")).to_be_visible(timeout=30000)
        assert_color(page,"rgb(11, 20, 16)")
        theme(page,"System")
        page.emulate_media(color_scheme="dark"); assert_color(page,"rgb(11, 20, 16)")
        page.emulate_media(color_scheme="light"); assert_color(page,"rgb(245, 247, 242)")
        for width,height in [(1366,768),(1024,768),(768,1024),(390,844),(360,800)]:
            page.set_viewport_size({"width":width,"height":height});page.wait_for_timeout(250)
            no_overflow(page)
            column_layout(page,".st-key-fd_leaf_panel",width<=800)
            column_layout(page,".st-key-fd_context",width<=800)
        page.set_viewport_size({"width":390,"height":844})
        page.get_by_text("Coordinates",exact=True).click()
        expect(page.get_by_text("Latitude",exact=True)).to_be_visible();no_overflow(page)
        page.screenshot(path=str(ARTIFACTS/"mobile-live.png"),full_page=True)
        select_sample(page,"Wheat rust")
        action.click();expect(page.get_by_text("Crop health report",exact=True)).to_be_visible()
        no_overflow(page)
        theme(page,"Dark");assert_color(page,"rgb(11, 20, 16)"); no_overflow(page)
        expect(action).to_have_css("background-color","rgb(22, 101, 52)")
        expect(action).to_have_css("color","rgb(255, 255, 255)")
        expect(page.get_by_text("Technical details & API activity",exact=True)).to_have_count(0)
        page.get_by_text("Advanced options",exact=True).click()
        page.get_by_text("Developer mode",exact=True).click()
        expect(page.get_by_text("Technical details & API activity",exact=True)).to_be_visible()
        page.get_by_text("Developer mode",exact=True).click()
        expect(page.get_by_text("Technical details & API activity",exact=True)).to_have_count(0)
        page.screenshot(path=str(ARTIFACTS/"mobile-sample-dark.png"),full_page=True)
        print("PASS: real Chromium | native photo mode, upload rejection, preserved upload/crop/coordinates, true photo cards, samples, bilingual report, native theme and refresh/System, summary download, diagnostics and five responsive widths")
        browser.close()


if __name__=="__main__":main()
