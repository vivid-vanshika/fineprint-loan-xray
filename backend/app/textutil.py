import re
import unicodedata

AMT = r"(?:₹|Rs\.?|INR|Rupees)\s*([0-9][0-9,]*(?:\.[0-9]+)?)"
NUM = r"([0-9]+(?:\.[0-9]+)?)"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "")
    s = s.replace("₹", "₹").replace("–", "-").replace("—", "-")
    s = re.sub(r"[ \t ]+", " ", s)
    return s


def money(s: str):
    try:
        return float(s.replace(",", ""))
    except (ValueError, AttributeError):
        return None


_BULLET = re.compile(r"^(?:[-•*▪●]|\(?[0-9a-zA-Z]{1,3}[.)]|section\b|clause\b)", re.I)


def lines_of(pages):
    """pages: [{'page': 1, 'text': '...'}] -> [(page, logical_line)].

    PDF text extraction and OCR break long sentences across lines. A line is joined
    with the next one when it doesn't end a sentence and the next one looks like a
    continuation (starts lower-case, with a digit/₹, or the line ends with a comma/and/or).
    """
    out = []
    for p in pages:
        pg = int(p.get("page", 1))
        raw = [ln.strip() for ln in norm(p.get("text", "")).splitlines()]
        raw = [ln for ln in raw if ln]
        buf = ""
        for ln in raw:
            if buf:
                cont = (not re.search(r"[.:;!?)]$", buf)) and not _BULLET.match(ln) and (
                    re.match(r"^[a-z0-9₹(]", ln) or re.search(r"(,|\band|\bor|\bof|\bto|\bthe|\bfor|\bon|\bin|\bby|\bwith|-)$", buf))
                if cont and len(buf) < 400:
                    buf = buf + " " + ln
                    continue
                out.append((pg, buf))
            buf = ln
        if buf:
            out.append((pg, buf))
    return out


def full_text(pages) -> str:
    return "\n".join(norm(p.get("text", "")) for p in pages)


def field(value, quote, page):
    return {"value": value, "quote": quote, "page": page}
