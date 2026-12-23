"""Browser test: drives the real site and saves screenshots. Usage: python3 shots.py <outdir>"""
import sys, os
from playwright.sync_api import sync_playwright

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
URL = "http://localhost:8000/"
PDF = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "samples", "pdf", "03_kiran_finance_wrong_apr.pdf"))
NAMES = ["QuickRupee", "Sahyog", "Kiran", "PayLater", "Vardhan", "Griha", "Suraksha"]
errors = []


def shot(page, name, full=True):
    page.wait_for_timeout(500)
    page.screenshot(path=f"{OUT}/{name}.png", full_page=full)


def open_sample(page, title):
    page.goto(URL)
    page.wait_for_selector(".srow")
    page.get_by_role("button", name="Open").nth(NAMES.index(title)).click()
    page.wait_for_selector(".topbar")
    page.wait_for_timeout(1100)  # count-up


def nav(page, label):
    page.locator(f'.rail-nav .nb[aria-label="{label}"]').click()
    page.wait_for_timeout(300)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    d = b.new_page(viewport={"width": 1440, "height": 900})
    d.on("console", lambda m: errors.append(f"console {m.type}: {m.text}") if m.type in ("error",) else None)
    d.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    d.goto(URL); d.wait_for_selector(".srow"); d.wait_for_timeout(2200)
    shot(d, "01_landing_en")
    d.get_by_role("button", name="हिंदी").click(); shot(d, "02_landing_hi", full=False)
    d.get_by_role("button", name="English").click()

    open_sample(d, "QuickRupee")
    shot(d, "03_overview_quickrupee")
    d.locator(".rowlist .ev").first.click(); shot(d, "04_overview_evidence", full=False)
    d.keyboard.press("Escape")
    nav(d, "Terms"); shot(d, "05_terms")
    nav(d, "Clause graph"); d.wait_for_timeout(900); shot(d, "06_graph", full=False)
    d.locator(".gedge foreignObject div").first.click(); d.wait_for_timeout(400); shot(d, "07_graph_edge", full=False)
    d.get_by_role("button", name="Simulate this impact").click(); shot(d, "08_sim_late")
    d.locator(".scard").nth(1).click(); shot(d, "09_sim_miss")
    d.locator(".scard").nth(2).click(); shot(d, "10_sim_prepay_blocked")
    d.locator(".scard").nth(3).click(); shot(d, "10b_sim_rate_blocked")
    nav(d, "Ask")
    d.get_by_role("button", name="What if I pay late?").click(); d.wait_for_timeout(700)
    d.get_by_role("button", name="Who is the lender?").click(); d.wait_for_timeout(700)
    d.locator(".composer input").fill("Is there a gym membership included?"); d.locator(".composer form").evaluate("f => f.requestSubmit()"); d.wait_for_timeout(700)
    shot(d, "11_ask", full=False)
    nav(d, "Clause graph"); d.get_by_role("button", name="Cascade list").click(); shot(d, "11b_cascade", full=False)

    open_sample(d, "Sahyog")
    shot(d, "12_overview_bank")
    nav(d, "Clause graph"); d.wait_for_timeout(900); shot(d, "13_graph_bank", full=False)
    nav(d, "Simulator"); d.locator(".scard").nth(2).click(); shot(d, "14_sim_prepay_bank")

    open_sample(d, "Griha")
    nav(d, "Simulator"); d.locator(".scard").nth(3).click(); shot(d, "15_sim_rate")

    open_sample(d, "Vardhan")
    nav(d, "Clause graph"); d.wait_for_timeout(900); shot(d, "16_graph_vardhan", full=False)
    d.get_by_role("button", name="हिं").click(); nav(d, "ओवरव्यू"); d.wait_for_timeout(900); shot(d, "17_overview_vardhan_hi")
    nav(d, "शर्तों का ग्राफ़"); d.wait_for_timeout(900); shot(d, "17b_graph_hi", full=False)
    d.get_by_role("button", name="EN").click()

    open_sample(d, "Suraksha")
    shot(d, "17c_insurance")

    # real upload of a PDF, read in the browser by pdf.js, with the analysing screen
    d.goto(URL); d.wait_for_selector(".drop input")
    d.locator(".drop input").set_input_files(PDF)
    d.wait_for_selector(".an", timeout=10000); d.screenshot(path=f"{OUT}/18a_analysing.png")
    d.wait_for_selector(".topbar", timeout=30000); d.wait_for_timeout(1200)
    shot(d, "18_upload_pdf")
    metrics_text = d.inner_text(".metrics")

    m = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    m.on("pageerror", lambda e: errors.append(f"mobile pageerror: {e}"))
    m.goto(URL); m.wait_for_selector(".srow"); m.wait_for_timeout(2200)
    shot(m, "19_m_landing")
    open_sample(m, "QuickRupee")
    shot(m, "20_m_overview")
    nav(m, "Clause graph"); shot(m, "21_m_cascade")
    m.locator(".cnode").first.click(); shot(m, "22_m_sheet", full=False)
    m.keyboard.press("Escape")
    nav(m, "Simulator"); shot(m, "23_m_sim")
    nav(m, "Ask"); m.get_by_role("button", name="What if I pay late?").click(); m.wait_for_timeout(700); shot(m, "24_m_ask", full=False)
    b.close()

print("metrics after upload:", metrics_text.replace("\n", " | "))
print("ERRORS:", errors or "none")
