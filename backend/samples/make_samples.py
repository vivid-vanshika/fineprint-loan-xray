"""Builds the fictional demo documents as JSON (for the app's 'Try a sample' button
and the tests) and as PDFs (to print for the live photo demo).

All names, people and numbers are fictional.
Run: python3 make_samples.py
"""
import json
import os

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
NOTE = "Fictional sample document created for the FinePrint demo. Not a real offer."

DOCS = [
 {
  "id": "01_quickrupee_loan_app",
  "title": "QuickRupee instant-loan app terms",
  "kind": "loan",
  "pages": [
"""QuickRupee - Instant Personal Loan
Loan Terms and Conditions
""" + NOTE + """
App Name: QuickRupee
Lending Partner: As assigned by the Platform from time to time
Borrower: Arjun Mehta
Mobile: 9876543210
PAN: ABCDE1234F
Date of disbursal: 02 January 2027
1. Loan Details
Loan Amount: ₹10,000
Processing Fee: ₹1,186 (deducted from disbursal)
GST on Processing Fee: ₹214 (deducted from disbursal)
Net Disbursed Amount: ₹8,600
Rate of Interest: 7% per month (flat)
Tenure: 60 days
Total Repayment Amount: ₹11,400, payable in one instalment on day 60 from the date of disbursal.
Due date: 03 March 2027
2. Default and Charges
If the Borrower fails to pay the repayment amount on the due date, the Borrower shall be in default.
Late payment charge: 2% per day on the loan amount until full repayment.
Other charges as applicable may be levied at the sole discretion of the Platform.
3. Repayment
The Borrower authorises an e-mandate (auto-debit) on the linked bank account for up to ₹25,000.
Bounce charge: ₹750 for every failed auto-debit attempt.""",
"""4. Permissions and Data
By using the App, the Borrower grants permission to access the contact list, call logs and photo gallery on the device for credit assessment and recovery.
The App may store this data on its servers for as long as it considers necessary.
5. Recovery
In case of default, the Platform or its agents may reach out to the Borrower's family members and references.
6. Prepayment
Prepayment is not permitted before the due date.
7. Governing Law
These terms are governed by the laws of India.
8. Acceptance
By clicking "I Agree", the Borrower accepts all terms above."""
  ],
  "expected": {"received": 8600, "total_repay": 11400, "apr_pct": 198.1,
               "flags": ["L2", "L3", "L4", "L6", "L7", "L8", "L9", "L10", "L11", "L12"], "verdict": "red"},
 },
 {
  "id": "02_sahyog_bank_personal_loan",
  "title": "Sahyog Bank personal loan with KFS",
  "kind": "loan",
  "pages": [
"""Sahyog Bank Ltd
Personal Loan Agreement
""" + NOTE + """
Lender: Sahyog Bank Ltd
Borrower: Neha Shah
Customer ID: SB-PL-204411
Key Facts Statement (KFS)
Loan amount: ₹1,00,000
Rate of interest: 18% per annum (reducing balance, fixed)
Loan tenure: 12 months
Number of instalments: 12
EMI amount: ₹9,168
Processing fee (3% of loan amount + 18% GST): ₹3,540
Net disbursed amount: ₹96,460
Total amount payable: ₹1,10,016
Annual Percentage Rate (APR): 25.0%
Date of first EMI: 05 February 2027
Cooling-off / look-up period: 3 days from disbursal, during which you may exit by repaying the principal and proportionate APR without any penalty.""",
"""Other terms
Default: If the Borrower fails to pay any EMI on its due date, the Borrower shall be in default of that EMI.
Late payment fee: ₹500 for each EMI not paid by its due date.
Penal charges: 2% per month on the overdue instalment amount only.
Bounce charge: ₹590 (including GST) for each dishonoured NACH presentation.
Repayment: NACH mandate for the EMI amount of ₹9,168 per month.
Foreclosure: allowed after 6 EMIs; foreclosure charge 2% of principal outstanding.
Recovery agents will follow the Bank's fair practices code and will not contact anyone other than the Borrower.
Grievance redressal: write to the Nodal Officer at the branch, or approach the RBI Ombudsman if not resolved in 30 days."""
  ],
  "expected": {"received": 96460, "total_repay": 110016, "apr_pct": 25.0,
               "flags": ["L0", "G_kfs", "G_lender", "G_cool"], "verdict": "green"},
 },
 {
  "id": "03_kiran_finance_wrong_apr",
  "title": "Kiran Finance loan (APR mismatch)",
  "kind": "loan",
  "pages": [
"""Kiran Finance Ltd (NBFC)
Loan Agreement and Key Facts Statement
""" + NOTE + """
Lender: Kiran Finance Ltd
Digital Lending App: KiranCash
Key Facts Statement
Loan amount: ₹50,000
Rate of interest: 24% per annum (reducing balance)
Loan tenure: 12 months
Number of instalments: 12
EMI amount: ₹4,728
Processing fee including GST: ₹1,180
Net disbursed amount: ₹48,820
Total amount payable: ₹56,736
Annual Percentage Rate (APR): 24.0%
Cooling-off period: 1 day from disbursal.
Default: If any EMI is not paid on its due date, the Borrower shall be in default.
Penal charges: ₹500 per missed EMI on the overdue amount.
Repayment by NACH mandate of ₹4,728 per month."""
  ],
  "expected": {"received": 48820, "total_repay": 56736, "apr_pct": 28.7,
               "flags": ["L5", "L0", "G_kfs", "G_dla", "G_lender", "G_cool"], "verdict": "red"},
 },
 {
  "id": "04_paylater_bnpl",
  "title": "PayLater Plus buy-now-pay-later",
  "kind": "loan",
  "pages": [
"""PayLater Plus - Buy Now Pay Later Agreement
""" + NOTE + """
App Name: PayLater Plus
Lender: Zipcart Finance Pvt Ltd (NBFC)
Purchase amount: ₹6,000
Convenience fee: ₹299 (charged at the time of purchase)
Repayment: 3 monthly instalments
Monthly instalment amount: ₹2,150
Number of instalments: 3
Late fee: ₹500 per missed instalment.
Other charges as applicable from time to time will be shown in the App.
You authorise auto-debit from your bank account up to ₹50,000 for dues under this facility."""
  ],
  "expected": {"received": 5701, "total_repay": 6450, "apr_pct": 77.2,
               "flags": ["L1", "L4", "L7", "L9", "L10", "L11", "G_lender"], "verdict": "red"},
 },
 {
  "id": "05_vardhan_msme_equipment",
  "title": "Vardhan MSME equipment-finance loan (flat rate)",
  "kind": "loan",
  "pages": [
"""Vardhan Equipment Finance Ltd
MSME Equipment Finance Agreement
""" + NOTE + """
Lender: Vardhan Equipment Finance Ltd
Borrower: Shree Ganesh Fabrication Works
Key Facts Statement
Loan amount: ₹5,00,000
Rate of interest: 21% per annum (flat)
Loan tenure: 24 months
Number of instalments: 24
EMI amount: ₹29,583
Documentation charge including GST: ₹5,900
Net disbursed amount: ₹4,94,100
Annual Percentage Rate (APR): 21%
Schedule of charges: all fees and charges payable under this loan are listed in Annexure A.""",
"""General conditions
Default: If any EMI is not paid on its due date, the Borrower shall be in default.
Penal interest: 3% per month, compounded monthly, on the entire outstanding loan in case of any delay.
Bounce charge: ₹1,000 for each dishonoured NACH presentation.
Repayment by NACH mandate of ₹29,583 per month.
Foreclosure: not permitted during the first 12 months; thereafter a charge of 4% of principal outstanding applies.
Any other charges as decided by the Lender from time to time shall also be payable."""
  ],
  "expected": {"received": 494100, "total_repay": 709992, "apr_pct": 37.6,
               "flags": ["L0", "L1", "L5", "L9", "L12", "G_kfs", "G_lender"], "verdict": "red"},
 },
 {
  "id": "06_griha_floating_rate_loan",
  "title": "Griha Finance floating-rate loan",
  "kind": "loan",
  "pages": [
"""Griha Finance Ltd
Home Improvement Loan Agreement
""" + NOTE + """
Lender: Griha Finance Ltd
Borrower: Rohan Desai
Key Facts Statement
Loan amount: ₹5,00,000
Rate of interest: 10.5% per annum (floating, linked to the RBI repo rate plus a spread of 5.0%)
Loan tenure: 36 months
Number of instalments: 36
EMI amount: ₹16,251
Processing fee including GST: ₹5,900
Net disbursed amount: ₹4,94,100
Total amount payable: ₹5,85,036
Annual Percentage Rate (APR): 11.3%
Date of first EMI: 10 February 2027
Cooling-off period: 3 days from disbursal.""",
"""Interest reset
The rate of interest changes whenever the repo rate changes. The EMI will be kept the same and the tenure adjusted, unless the Borrower asks to change the EMI instead.
Default and charges
Default: If any EMI is not paid on its due date, the Borrower shall be in default of that EMI.
Penal charges: ₹750 per month of delay on the overdue instalment.
Bounce charge: ₹500 for each dishonoured NACH presentation.
Repayment by NACH mandate of ₹16,251 per month.
Prepayment: the Borrower may prepay in full at any time. No foreclosure or part-prepayment charges apply to this floating-rate loan."""
  ],
  "expected": {"received": 494100, "total_repay": 585036, "apr_pct": 11.3,
               "flags": ["G_kfs", "G_lender", "G_cool"], "verdict": "green"},
 },
 {
  "id": "07_suraksha_health_policy",
  "title": "Suraksha Health Plus insurance policy",
  "kind": "insurance",
  "pages": [
"""Navjeevan General Insurance Co. Ltd
Suraksha Health Plus - Policy Wording and Schedule
""" + NOTE + """
Policy Schedule
Insured person: Kamla Ben Patel
Sum Insured: ₹5,00,000
Annual Premium: ₹12,400 (including GST)
Policy period: 1 year
3. Waiting periods
Pre-existing diseases are covered only after 36 months of continuous coverage with us.
Specific illnesses such as hernia and joint disorders: 24 months waiting period.
4. Limits
Room rent: up to 1% of sum insured per day. ICU: up to 2% of sum insured per day.
If a higher room category is chosen, all associated medical expenses are reduced in the same proportion.
Co-payment: 20% of every admissible claim is payable by the insured person.
Cataract surgery: up to ₹40,000 per eye.
Knee replacement: up to ₹1,00,000 per knee.""",
"""5. Exclusions
- Cosmetic or plastic surgery
- Dental treatment unless caused by an accident
- Spectacles, contact lenses and hearing aids
- Treatment outside India
- Injuries from adventure sports
- Any treatment taken as an outpatient (OPD)
6. Claims
Cashless claims must be intimated 48 hours before a planned admission.
Reimbursement claims must be filed within 30 days of discharge."""
  ],
  "expected": {"flags": ["I1", "I2", "I3", "I4", "I4", "I5", "I6"], "verdict": "red"},
 },
]

def build_pdf(doc, path):
    pdfmetrics.registerFont(TTFont("DV", FONT_DIR + "DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("DVB", FONT_DIR + "DejaVuSans-Bold.ttf"))
    W, H = A4
    c = canvas.Canvas(path, pagesize=A4)
    c.setTitle(doc["title"])
    for i, page in enumerate(doc["pages"]):
        y = H - 22 * mm
        for j, line in enumerate(page.split("\n")):
            head = (i == 0 and j < 2) or (line[:2].strip().rstrip(".").isdigit() and len(line) < 40) or line in ("Key Facts Statement (KFS)", "Key Facts Statement", "Policy Schedule", "Other terms")
            note = line == NOTE
            font, size = ("DVB", 13 if (i == 0 and j == 0) else 11) if head else ("DV", 10)
            if note:
                font, size = "DV", 8
            c.setFont(font, size)
            c.setFillGray(0.45 if note else 0)
            for k, part in enumerate(simpleSplit(line, font, size, W - 40 * mm)):
                c.drawString(20 * mm, y, part)
                y -= size * 1.45
            y -= 2.5 if head else 1.5
        c.setFont("DV", 8); c.setFillGray(0.5)
        c.drawRightString(W - 20 * mm, 12 * mm, f"Page {i + 1} of {len(doc['pages'])}")
        c.showPage()
    c.save()


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "json"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "pdf"), exist_ok=True)
    for d in DOCS:
        data = {"title": d["title"], "kind": d["kind"],
                "pages": [{"page": i + 1, "text": t} for i, t in enumerate(d["pages"])],
                "expected": d["expected"]}
        with open(os.path.join(HERE, "json", d["id"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        build_pdf(d, os.path.join(HERE, "pdf", d["id"] + ".pdf"))
        print("built", d["id"])
