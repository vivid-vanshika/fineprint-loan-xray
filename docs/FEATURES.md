# FinePrint features

What each feature does, and the rules it follows.

## 1. Real cost overview
- Shows four figures side by side: advertised loan, net received, total repayment and borrowing cost.
- Works out the effective APR from the real cash flows (IRR), counting every upfront fee. The lender's own number is never copied.
- Every figure links to the clause and page it came from.

## 2. Terms with proof (document analyzer)
- Reads 21 key terms in 5 groups: parties, money, interest and repayment, charges, permissions and rights.
- Each term is marked **found**, **low confidence** or **not found**. Nothing is guessed.
- Values from blurry scanned pages are marked low confidence and left out of the maths.

## 3. Clause impact graph
- Links clauses in four ways: **triggers**, **adds to**, **depends on** and **conflicts with**.
- Every link shows both clauses and the reason they are connected.
- Also shown as a step-by-step list on phones.

## 4. Scenario simulator
- Four scenarios: pay late, miss one EMI, prepay in full, and rate change (floating-rate loans only).
- Uses the agreement's own fee formulas. No AI is involved in the maths.
- If the agreement leaves out a number, it says *"Not stated, so this scenario can't be calculated reliably"* instead of guessing.

## 5. Ask the agreement
- Answers questions in English or Hindi.
- Every answer quotes the exact clause and page.
- If nothing in the document covers the question, it says *"This document doesn't say."*

## 6. Red-flag checks
- Rules based on RBI digital-lending guidelines: very high APR, large upfront deductions, a missing Key Facts Statement, a stated APR that doesn't match the real one, apps asking for contacts or photos, a vague lender name, and more.
- Separate checks for health-insurance policies: waiting periods for existing illnesses, co-payment, room-rent caps, limits on treatments, exclusions and a missing Customer Information Sheet.
- Findings are worded as "worth checking", never "illegal".

## 7. Reads PDFs and photos
- Text PDFs are read with pdf.js, in the browser.
- Scanned pages and photos are read with Tesseract.js OCR, also in the browser and also offline.

## 8. Private by design
- PAN, Aadhaar, phone, email and account numbers are masked before anything reaches the AI.
- There is no database, and documents are never stored.

## 9. Fast, in English and Hindi
- The first result appears in under a second, using the built-in rules.
- The AI double-check runs in the background and updates the page when it finishes.
- The whole interface also works in Hindi.
