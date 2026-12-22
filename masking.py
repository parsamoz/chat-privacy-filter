import re

AT = r"(?:@|\s*[\[(]at[\])]\s*)"      # @ or [at] or (at)
DOT = r"(?:\.|\s*[\[(]dot[\])]\s*)"   # . or [dot] or (dot)
EMAIL = re.compile(rf"(?<![\w.+-])[\w.+-]+{AT}[\w-]+(?:{DOT}[\w-]+)+", re.IGNORECASE)

DEPARTMENT = r"(?:\d{2}|2[AB])"       # two digits, or 2A / 2B for Corsica
FRENCH_ID = re.compile(rf"(?<!\d)[12](?:\s?\d{{2}}){{2}}\s?{DEPARTMENT}(?:\s?\d{{3}}){{2}}\s?\d{{2}}(?!\d)", re.IGNORECASE)

PREFIX = r"(?:(?:\+|00)33[\s.-]?(?:\(0\)[\s.-]?)?|0)"  # 0, +33, 0033, +33 (0) or 0033 (0)
PHONE = re.compile(rf"(?<!\d){PREFIX}[1-9](?:[\s.-]?\d{{2}}){{4}}(?!\d)")


def mask_personal_data(text):
    counts = {}
    text, counts["email"] = EMAIL.subn("[EMAIL]", text)
    text, counts["id"] = FRENCH_ID.subn("[ID]", text)
    text, counts["phone"] = PHONE.subn("[PHONE]", text)
    return text, counts


if __name__ == "__main__":
    tests = [
        # (message, expected result)
        ("Write to parsa.test@example.com please", "Write to [EMAIL] please"),
        ("Call me at 06 12 34 56 78 or +33 6 12 34 56 78", "Call me at [PHONE] or [PHONE]"),
        ("My ID number is 1 85 05 78 006 084 36", "My ID number is [ID]"),
        ("Contact Marie: +33612345678 or marie.dupont@example.fr", "Contact Marie: [PHONE] or [EMAIL]"),
        ("My email is parsa [at] example [dot] com", "My email is [EMAIL]"),
        # International phone formats
        ("Call 0033 6 39 98 24 61 after 6 pm", "Call [PHONE] after 6 pm"),
        ("Son fixe : 0033199004752", "Son fixe : [PHONE]"),
        ("My mobile is +33 (0)6 39 98 11 08", "My mobile is [PHONE]"),
        ("Office: +33(0)465712290.", "Office: [PHONE]."),
        ("Appelle le 0033 (0)5.36.49.70.15 demain", "Appelle le [PHONE] demain"),
        ("Fax +33-2-61-91-08-33", "Fax [PHONE]"),
        # Corsican ID numbers
        ("Born in Ajaccio: 1 78 11 2A 033 207 19", "Born in Ajaccio: [ID]"),
        ("Mon numéro est 294062B12004555, merci", "Mon numéro est [ID], merci"),
        ("My file: 2 01 08 2b 050 311 02", "My file: [ID]"),
        # Normal messages: should NOT change
        ("The resistor is 4700 ohms and the capacitor is 10 nF", None),
        ("Meet me at example.com", None),
        ("Explain the (dot) product of two vectors", None),
        ("What do 0033 and +33 (0) mean in a phone number?", None),
        ("The part number is 0033 1234 and the box is 2A 004", None),
        ("Take bus 2B at 18 30, then line 12 to stop 2A", None),
        ("The meeting is on 2026 12 22 at 10 30 in room 118", None),
    ]
    correct = 0
    for message, expected in tests:
        masked, counts = mask_personal_data(message)
        ok = masked == (expected or message)  # None means: no change expected
        correct += ok
        print("OK   " if ok else "WRONG", masked, counts)
    print(f"{correct}/{len(tests)} correct")
    print("Known failure, not masked:", mask_personal_data("My number is zero six, 12 34 56 78")[0])
