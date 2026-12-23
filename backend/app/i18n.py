"""All user-facing text in English, Hindi and Gujarati.

Every message is a template; rules fill in the numbers. Keeping the wording here
(instead of asking the AI to write it) means the explanation is always the same,
always correct, and works offline.
"""

LANGS = ("en", "hi", "gu")


def fmt_inr(amount) -> str:
    """Indian digit grouping: 110016 -> ₹1,10,016."""
    if amount is None:
        return "—"
    neg = amount < 0
    n = int(round(abs(amount)))
    s = str(n)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ",".join(groups) + "," + tail
    return ("-₹" if neg else "₹") + s


def fmt_pct(x, digits=None) -> str:
    """0.2500 -> '25%', 1.98 -> '198%'."""
    if x is None:
        return "—"
    v = x * 100
    if digits is None:
        digits = 0 if v >= 100 else 1
    s = f"{v:.{digits}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s + "%"


M = {
    # ---------------------------------------------------------------- verdicts
    "verdict_red": {
        "en": "High risk: read the red flags before you sign",
        "hi": "ज़्यादा जोखिम: साइन करने से पहले लाल चेतावनियाँ पढ़ें",
        "gu": "વધુ જોખમ: સહી કરતાં પહેલાં લાલ ચેતવણીઓ વાંચો",
    },
    "verdict_amber": {
        "en": "Check these points before you sign",
        "hi": "साइन करने से पहले इन बातों की जाँच करें",
        "gu": "સહી કરતાં પહેલાં આ મુદ્દા તપાસો",
    },
    "verdict_green": {
        "en": "No major problems found",
        "hi": "कोई बड़ी समस्या नहीं मिली",
        "gu": "કોઈ મોટી સમસ્યા મળી નથી",
    },
    # ---------------------------------------------------------------- money card
    "money_line": {
        "en": "You get {received} → You repay {repay}",
        "hi": "आपको मिलेंगे {received} → आप चुकाएँगे {repay}",
        "gu": "તમને મળશે {received} → તમે ચૂકવશો {repay}",
    },
    "money_days": {
        "en": "in {days} days",
        "hi": "{days} दिनों में",
        "gu": "{days} દિવસમાં",
    },
    "money_emis": {
        "en": "in {n} instalments of {emi}",
        "hi": "{emi} की {n} किस्तों में",
        "gu": "{emi}ના {n} હપ્તામાં",
    },
    "apr_label": {
        "en": "True yearly cost (APR, all charges)",
        "hi": "असली सालाना लागत (APR, सभी शुल्क मिलाकर)",
        "gu": "સાચો વાર્ષિક ખર્ચ (APR, બધા ચાર્જ સાથે)",
    },
    "advertised": {
        "en": "Advertised: {what}",
        "hi": "विज्ञापन में: {what}",
        "gu": "જાહેરાતમાં: {what}",
    },
    "ins_line": {
        "en": "Cover {sum} · Premium {premium} a year",
        "hi": "कवर {sum} · प्रीमियम {premium} सालाना",
        "gu": "કવર {sum} · પ્રીમિયમ {premium} વાર્ષિક",
    },
    # ---------------------------------------------------------------- loan flags
    "L0_t": {
        "en": "Real cost {apr} vs advertised {stated}",
        "hi": "असली लागत {apr}, जबकि बताया गया {stated}",
        "gu": "સાચો ખર્ચ {apr}, જ્યારે જણાવેલ {stated}",
    },
    "L0_d": {
        "en": "Fees deducted upfront make the yearly cost higher than the headline interest rate. Compare loans by APR, not by interest rate.",
        "hi": "पहले से कटने वाली फीस के कारण सालाना लागत बताई गई ब्याज दर से ज़्यादा है। लोन की तुलना ब्याज दर से नहीं, APR से करें।",
        "gu": "પહેલેથી કપાતી ફીને કારણે વાર્ષિક ખર્ચ જણાવેલા વ્યાજ દર કરતાં વધુ છે. લોનની સરખામણી વ્યાજ દરથી નહીં, APRથી કરો.",
    },
    "L1_t": {
        "en": "Expensive loan: about {apr} a year",
        "hi": "महँगा लोन: सालाना लगभग {apr}",
        "gu": "મોંઘી લોન: વર્ષે આશરે {apr}",
    },
    "L1_d": {
        "en": "Counting every fee, this loan costs about {apr} per year.",
        "hi": "सभी फीस जोड़ने पर यह लोन हर साल लगभग {apr} पड़ता है।",
        "gu": "બધી ફી ગણતાં આ લોન દર વર્ષે આશરે {apr} પડે છે.",
    },
    "L2_t": {
        "en": "Extremely expensive: about {apr} a year",
        "hi": "बहुत ज़्यादा महँगा: सालाना लगभग {apr}",
        "gu": "અત્યંત મોંઘી: વર્ષે આશરે {apr}",
    },
    "L2_d": {
        "en": "You pay back {repay} for {received} received. That is far above normal personal-loan rates.",
        "hi": "{received} लेकर आपको {repay} लौटाने होंगे। यह सामान्य पर्सनल लोन से बहुत ज़्यादा है।",
        "gu": "{received} લઈને તમારે {repay} પાછા આપવા પડશે. આ સામાન્ય પર્સનલ લોન કરતાં ઘણું વધારે છે.",
    },
    "L3_t": {
        "en": "{amount} cut before you get the money",
        "hi": "पैसे मिलने से पहले ही {amount} काट लिए जाएँगे",
        "gu": "પૈસા મળે તે પહેલાં જ {amount} કપાઈ જશે",
    },
    "L3_d": {
        "en": "Fees of {pct} of the loan are deducted upfront, so you receive only {received}.",
        "hi": "लोन का {pct} फीस के रूप में पहले ही कट जाएगा, इसलिए आपको सिर्फ़ {received} मिलेंगे।",
        "gu": "લોનના {pct} ફી તરીકે પહેલેથી કપાઈ જશે, તેથી તમને ફક્ત {received} મળશે.",
    },
    "L4_t": {
        "en": "Yearly cost (APR) not shown",
        "hi": "सालाना लागत (APR) नहीं बताई गई",
        "gu": "વાર્ષિક ખર્ચ (APR) બતાવ્યો નથી",
    },
    "L4_d": {
        "en": "RBI requires lenders to give a Key Facts Statement with the APR for retail loans. Ask for it before you sign.",
        "hi": "RBI के नियम के अनुसार रिटेल लोन के साथ APR वाला Key Facts Statement देना ज़रूरी है। साइन करने से पहले इसे माँगें।",
        "gu": "RBIના નિયમ મુજબ રિટેલ લોન સાથે APR વાળું Key Facts Statement આપવું જરૂરી છે. સહી કરતાં પહેલાં તે માંગો.",
    },
    "L5_t": {
        "en": "Stated APR {stated} doesn't match the real cost {apr}",
        "hi": "लिखा गया APR {stated} असली लागत {apr} से मेल नहीं खाता",
        "gu": "લખેલો APR {stated} સાચા ખર્ચ {apr} સાથે મેળ ખાતો નથી",
    },
    "L5_d": {
        "en": "We recalculated the APR from the money you receive and the repayments. Ask the lender to explain the difference.",
        "hi": "हमने मिलने वाली रकम और किस्तों से APR दोबारा निकाला है। लेंडर से इस अंतर का कारण पूछें।",
        "gu": "મળતી રકમ અને હપ્તાઓ પરથી અમે APR ફરી ગણ્યો છે. લેન્ડરને આ તફાવતનું કારણ પૂછો.",
    },
    "L6_t": {
        "en": "App wants access to your {perms}",
        "hi": "ऐप आपके {perms} तक पहुँच माँग रहा है",
        "gu": "એપ તમારા {perms} સુધી પહોંચ માંગે છે",
    },
    "L6_d": {
        "en": "RBI's digital-lending rules say lending apps must not access phone data like contacts, files and call logs. This is a serious warning sign.",
        "hi": "RBI के डिजिटल लेंडिंग नियमों के अनुसार लोन ऐप संपर्क, फ़ाइलें और कॉल लॉग जैसा फ़ोन डेटा नहीं ले सकते। यह गंभीर चेतावनी है।",
        "gu": "RBIના ડિજિટલ લેન્ડિંગ નિયમો મુજબ લોન એપ સંપર્કો, ફાઇલો અને કૉલ લૉગ જેવો ફોન ડેટા લઈ શકતી નથી. આ ગંભીર ચેતવણી છે.",
    },
    "L7_t": {
        "en": "{name} not found in our copy of RBI's lending-app list",
        "hi": "{name} RBI की लोन-ऐप सूची की हमारी कॉपी में नहीं मिला",
        "gu": "{name} RBIની લોન-એપ યાદીની અમારી નકલમાં મળ્યું નથી",
    },
    "L7_d": {
        "en": "Check the app on RBI's official Digital Lending Apps directory before you borrow.",
        "hi": "उधार लेने से पहले RBI की आधिकारिक Digital Lending Apps सूची में ऐप जाँचें।",
        "gu": "ઉધાર લેતાં પહેલાં RBIની સત્તાવાર Digital Lending Apps યાદીમાં એપ તપાસો.",
    },
    "L8_t": {
        "en": "The actual lender is not named",
        "hi": "असली लोन देने वाले (बैंक/NBFC) का नाम नहीं है",
        "gu": "ખરેખર લોન આપનાર (બેંક/NBFC)નું નામ નથી",
    },
    "L8_d": {
        "en": "The document never says which bank or NBFC is giving the loan. You have the right to know who you owe money to.",
        "hi": "दस्तावेज़ में कहीं नहीं लिखा कि लोन कौन-सा बैंक या NBFC दे रहा है। आपको पता होना चाहिए कि पैसा किसे लौटाना है।",
        "gu": "દસ્તાવેજમાં ક્યાંય લખ્યું નથી કે લોન કઈ બેંક કે NBFC આપે છે. તમારે જાણવું જોઈએ કે પૈસા કોને ચૂકવવાના છે.",
    },
    "L9_t": {
        "en": "Some charges are not specified",
        "hi": "कुछ शुल्क साफ़ नहीं बताए गए",
        "gu": "કેટલાક ચાર્જ સ્પષ્ટ જણાવ્યા નથી",
    },
    "L9_d": {
        "en": "Phrases like \"other charges as applicable\" can hide extra costs. Ask for every charge in writing.",
        "hi": "\"अन्य शुल्क लागू\" जैसे शब्दों में अतिरिक्त खर्च छिप सकता है। हर शुल्क लिखित में माँगें।",
        "gu": "\"અન્ય ચાર્જ લાગુ\" જેવા શબ્દોમાં વધારાનો ખર્ચ છુપાયેલો હોઈ શકે. દરેક ચાર્જ લેખિતમાં માંગો.",
    },
    "L10_t": {
        "en": "Auto-debit allowed up to {max}",
        "hi": "{max} तक ऑटो-डेबिट की अनुमति",
        "gu": "{max} સુધી ઑટો-ડેબિટની મંજૂરી",
    },
    "L10_d": {
        "en": "You are allowing them to take up to {max} from your account, more than your repayment of {due}.",
        "hi": "आप उन्हें अपने खाते से {max} तक काटने दे रहे हैं, जो आपकी किस्त {due} से ज़्यादा है।",
        "gu": "તમે તેમને તમારા ખાતામાંથી {max} સુધી કાપવાની છૂટ આપો છો, જે તમારા હપ્તા {due} કરતાં વધુ છે.",
    },
    "L11_t": {
        "en": "No cooling-off (exit) period mentioned",
        "hi": "कूलिंग-ऑफ़ (लोन छोड़ने की) अवधि का ज़िक्र नहीं",
        "gu": "કૂલિંગ-ઑફ (લોન છોડવાની) અવધિનો ઉલ્લેખ નથી",
    },
    "L11_d": {
        "en": "Digital loans should let you exit early by repaying the principal and proportionate cost, without a penalty. Ask about it.",
        "hi": "डिजिटल लोन में मूलधन और आनुपातिक लागत चुकाकर बिना पेनल्टी शुरुआत में लोन छोड़ने का विकल्प होना चाहिए। इसके बारे में पूछें।",
        "gu": "ડિજિટલ લોનમાં મૂળ રકમ અને પ્રમાણસર ખર્ચ ચૂકવીને દંડ વગર શરૂઆતમાં લોન છોડવાનો વિકલ્પ હોવો જોઈએ. તેના વિશે પૂછો.",
    },
    "L12_t": {
        "en": "Late fee charged on the whole loan",
        "hi": "लेट फीस पूरे लोन पर लगेगी",
        "gu": "લેટ ફી આખી લોન પર લાગશે",
    },
    "L12_d": {
        "en": "Late charges are calculated on the full loan amount or compound, so a short delay can become very costly.",
        "hi": "लेट चार्ज पूरी लोन रकम पर या चक्रवृद्धि रूप में लगता है, इसलिए थोड़ी देरी भी बहुत महँगी पड़ सकती है।",
        "gu": "લેટ ચાર્જ આખી લોન રકમ પર અથવા ચક્રવૃદ્ધિ રીતે લાગે છે, તેથી થોડું મોડું પણ ઘણું મોંઘું પડી શકે.",
    },
    # ---------------------------------------------------------------- good signs
    "G_kfs": {
        "en": "Key Facts Statement included",
        "hi": "Key Facts Statement दिया गया है",
        "gu": "Key Facts Statement આપેલું છે",
    },
    "G_cool": {
        "en": "Cooling-off period: {days} day{s}",
        "hi": "कूलिंग-ऑफ़ अवधि: {days} दिन",
        "gu": "કૂલિંગ-ઑફ અવધિ: {days} દિવસ",
    },
    "G_lender": {
        "en": "Lender named: {name}",
        "hi": "लेंडर का नाम: {name}",
        "gu": "લેન્ડરનું નામ: {name}",
    },
    "G_dla": {
        "en": "{name} found in our copy of RBI's lending-app list",
        "hi": "{name} RBI की लोन-ऐप सूची की हमारी कॉपी में मिला",
        "gu": "{name} RBIની લોન-એપ યાદીની અમારી નકલમાં મળ્યું",
    },
    "G_cis": {
        "en": "Customer Information Sheet included",
        "hi": "Customer Information Sheet दी गई है",
        "gu": "Customer Information Sheet આપેલી છે",
    },
    # ---------------------------------------------------------------- insurance
    "I1_t": {
        "en": "Existing illnesses covered only after {period}",
        "hi": "पहले से मौजूद बीमारियाँ {period} बाद ही कवर होंगी",
        "gu": "પહેલેથી રહેલી બીમારીઓ {period} પછી જ કવર થશે",
    },
    "I1_d": {
        "en": "If you already have a condition like diabetes or BP, claims for it are not paid during this waiting period.",
        "hi": "अगर आपको पहले से डायबिटीज़ या BP जैसी बीमारी है, तो इस वेटिंग पीरियड में उसका क्लेम नहीं मिलेगा।",
        "gu": "જો તમને પહેલેથી ડાયાબિટીસ કે BP જેવી બીમારી હોય, તો આ વેઇટિંગ પીરિયડમાં તેનો ક્લેમ નહીં મળે.",
    },
    "I2_t": {
        "en": "Room rent capped at {cap}",
        "hi": "कमरे का किराया {cap} तक सीमित",
        "gu": "રૂમ ભાડું {cap} સુધી મર્યાદિત",
    },
    "I2_d": {
        "en": "If you take a costlier room, the insurer can cut your whole hospital bill in proportion, not just the room charge.",
        "hi": "महँगा कमरा लेने पर बीमा कंपनी सिर्फ़ कमरे का नहीं, पूरे अस्पताल बिल का क्लेम उसी अनुपात में घटा सकती है।",
        "gu": "મોંઘો રૂમ લેશો તો વીમા કંપની ફક્ત રૂમનો નહીં, આખા હોસ્પિટલ બિલનો ક્લેમ એ જ પ્રમાણમાં ઘટાડી શકે.",
    },
    "I3_t": {
        "en": "You pay {pct}% of every claim",
        "hi": "हर क्लेम का {pct}% आपको खुद देना होगा",
        "gu": "દરેક ક્લેમના {pct}% તમારે જાતે ચૂકવવા પડશે",
    },
    "I3_d": {
        "en": "Co-payment means the insurer pays only the rest. On a ₹1,00,000 bill you would pay {example}.",
        "hi": "को-पेमेंट का मतलब है बाकी हिस्सा ही बीमा कंपनी देगी। ₹1,00,000 के बिल पर आपको {example} देने होंगे।",
        "gu": "કો-પેમેન્ટનો અર્થ છે કે બાકીનો ભાગ જ વીમા કંપની આપશે. ₹1,00,000ના બિલ પર તમારે {example} ચૂકવવા પડશે.",
    },
    "I4_t": {
        "en": "{name}: paid only up to {amount}",
        "hi": "{name}: सिर्फ़ {amount} तक मिलेगा",
        "gu": "{name}: ફક્ત {amount} સુધી મળશે",
    },
    "I4_d": {
        "en": "This treatment is paid only up to this amount, whatever your total cover.",
        "hi": "आपका कुल कवर कितना भी हो, इस इलाज के लिए सिर्फ़ इतनी रकम ही मिलेगी।",
        "gu": "તમારું કુલ કવર ગમે તેટલું હોય, આ સારવાર માટે ફક્ત આટલી રકમ જ મળશે.",
    },
    "I5_t": {
        "en": "{n} important things not covered",
        "hi": "{n} ज़रूरी चीज़ें कवर नहीं हैं",
        "gu": "{n} મહત્વની બાબતો કવર નથી",
    },
    "I6_t": {
        "en": "Customer Information Sheet not found",
        "hi": "Customer Information Sheet नहीं मिली",
        "gu": "Customer Information Sheet મળી નથી",
    },
    "I6_d": {
        "en": "IRDAI requires insurers to give a simple Customer Information Sheet. Ask the insurer for it.",
        "hi": "IRDAI के नियम के अनुसार बीमा कंपनी को आसान भाषा में Customer Information Sheet देनी होती है। इसे माँगें।",
        "gu": "IRDAIના નિયમ મુજબ વીમા કંપનીએ સરળ ભાષામાં Customer Information Sheet આપવી પડે છે. તે માંગો.",
    },
    # ---------------------------------------------------------------- units & bits
    "years": {"en": "{n} years", "hi": "{n} साल", "gu": "{n} વર્ષ"},
    "months": {"en": "{n} months", "hi": "{n} महीने", "gu": "{n} મહિના"},
    "pct_of_si": {"en": "{pct}% of sum insured per day", "hi": "बीमा राशि का {pct}% प्रतिदिन", "gu": "વીમા રકમના {pct}% પ્રતિ દિવસ"},
    "per_day": {"en": "{amount} per day", "hi": "{amount} प्रतिदिन", "gu": "{amount} પ્રતિ દિવસ"},
    "and": {"en": " and ", "hi": " और ", "gu": " અને "},
    "perm_contacts": {"en": "contacts", "hi": "संपर्क (contacts)", "gu": "સંપર્કો (contacts)"},
    "perm_call_logs": {"en": "call logs", "hi": "कॉल लॉग", "gu": "કૉલ લૉગ"},
    "perm_sms": {"en": "SMS messages", "hi": "SMS संदेश", "gu": "SMS સંદેશા"},
    "perm_files": {"en": "photo gallery", "hi": "फ़ोटो गैलरी", "gu": "ફોટો ગેલેરી"},
    "perm_location": {"en": "location", "hi": "लोकेशन", "gu": "લોકેશન"},
    # ---------------------------------------------------------------- summary / QA
    "summary_flags": {
        "en": "{n_red} serious warnings and {n_amber} points to check.",
        "hi": "{n_red} गंभीर चेतावनियाँ और {n_amber} बातें जाँचने लायक।",
        "gu": "{n_red} ગંભીર ચેતવણીઓ અને {n_amber} મુદ્દા તપાસવા જેવા.",
    },
    "disclaimer": {
        "en": "FinePrint explains documents. It is not legal or financial advice; confirm with the lender or insurer.",
        "hi": "FinePrint दस्तावेज़ समझाता है। यह कानूनी या वित्तीय सलाह नहीं है; लेंडर या बीमा कंपनी से पुष्टि करें।",
        "gu": "FinePrint દસ્તાવેજ સમજાવે છે. આ કાનૂની કે નાણાકીય સલાહ નથી; લેન્ડર કે વીમા કંપની સાથે ખાતરી કરો.",
    },
    "qa_found": {
        "en": "Here is what the document says about this:",
        "hi": "इस बारे में दस्तावेज़ में यह लिखा है:",
        "gu": "આ વિશે દસ્તાવેજમાં આ લખ્યું છે:",
    },
    "qa_none": {
        "en": "This document doesn't clearly say. Ask the lender or insurer in writing.",
        "hi": "इस दस्तावेज़ में यह साफ़ नहीं लिखा है। लेंडर या बीमा कंपनी से लिखित में पूछें।",
        "gu": "આ દસ્તાવેજમાં આ સ્પષ્ટ લખ્યું નથી. લેન્ડર કે વીમા કંપનીને લેખિતમાં પૂછો.",
    },
}


def t(key: str, **kw) -> dict:
    """Return {'en': ..., 'hi': ..., 'gu': ...} with placeholders filled.

    Values in kw may themselves be per-language dicts (e.g. a translated unit).
    """
    out = {}
    for lang in LANGS:
        vals = {k: (v[lang] if isinstance(v, dict) else v) for k, v in kw.items()}
        out[lang] = M[key][lang].format(**vals)
    return out


def join(items: list, lang_dicts=True) -> dict:
    """Join a list of per-language dicts into one per-language dict."""
    out = {}
    for lang in LANGS:
        parts = [i[lang] for i in items]
        if len(parts) <= 1:
            out[lang] = "".join(parts)
        else:
            out[lang] = ", ".join(parts[:-1]) + M["and"][lang] + parts[-1]
    return out
