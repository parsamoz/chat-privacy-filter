import re

AT = r"(?:@|\s*[\[(]at[\])]\s*)"      # @ or [at] or (at)
DOT = r"(?:\.|\s*[\[(]dot[\])]\s*)"   # . or [dot] or (dot)
EMAIL = re.compile(rf"(?<![\w.+-])[\w.+-]+{AT}[\w-]+(?:{DOT}[\w-]+)+", re.IGNORECASE)

DEPARTMENT = r"(?:\d{2}|2[AB])"       # two digits, or 2A / 2B for Corsica
FRENCH_ID = re.compile(rf"(?<!\d)[12](?:\s?\d{{2}}){{2}}\s?{DEPARTMENT}(?:\s?\d{{3}}){{2}}\s?\d{{2}}(?!\d)", re.IGNORECASE)

PREFIX = r"(?:(?:\+|00)33[\s.-]?(?:\(0\)[\s.-]?)?|0)"  # 0, +33, 0033, +33 (0) or 0033 (0)
PHONE = re.compile(rf"(?<!\d){PREFIX}[1-9](?:[\s.-]?\d{{2}}){{4}}(?!\d)")

# Any other long number: foreign phone, bank card, account number...
LONG_NUMBER = re.compile(
    r"(?<!\d)(?<!\d[.,])"          # not inside a number, not after a decimal point (3.14159265358)
    r"(?![01]+(?!\d))"             # not only 0 and 1 (binary numbers, 1000000000)
    r"(?:\d{9,}"                   # 9 digits or more, with no space
    r"|(?:\+|00)[1-9]\d?[ -]?(?:\(0\))?(?:[ -]?\d){8,}"  # foreign phone: +44 7544 899759, 0044 (0)7544 899759
    r"|0\d{4}[ -]\d{3}[ -]?\d{3,}"  # 07544 899759
    r"|[3-6]\d{3}(?:[ -]\d{4}){3,}(?:[ -]\d{1,3})?)"  # bank card or account: groups of 4 digits
    r"(?!\d|[.,]\d)"              # the number must stop here
)


def mask_personal_data(text):
    counts = {}
    text, counts["email"] = EMAIL.subn("[EMAIL]", text)
    text, counts["id"] = FRENCH_ID.subn("[ID]", text)
    text, counts["phone"] = PHONE.subn("[PHONE]", text)
    text, counts["number"] = LONG_NUMBER.subn("[NUMBER]", text)  # last: the exact rules go first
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
        # Other long numbers
        ("Call me on 07544899759656", "Call me on [NUMBER]"),
        ("My UK mobile is +44 7544 899759, thanks", "My UK mobile is [NUMBER], thanks"),
        ("Text 07544 899759.", "Text [NUMBER]."),
        ("Call 0044 7544 899759 or +44 (0)7544 899759", "Call [NUMBER] or [NUMBER]"),
        ("My card is 4111 1111 1111 1111", "My card is [NUMBER]"),
        ("IBAN FR76 3000 6000 0112 3456 7890 189", "IBAN FR76 [NUMBER]"),
        ("Compte 12345678901 et tel 06 12 34 56 78", "Compte [NUMBER] et tel [PHONE]"),
        # Normal messages: should NOT change
        ("The resistor is 4700 ohms and the capacitor is 10 nF", None),
        ("Meet me at example.com", None),
        ("Explain the (dot) product of two vectors", None),
        ("What do 0033 and +33 (0) mean in a phone number?", None),
        ("The part number is 0033 1234 and the box is 2A 004", None),
        ("Take bus 2B at 18 30, then line 12 to stop 2A", None),
        ("The meeting is on 2026 12 22 at 10 30 in room 118", None),
        ("Pi is 3.14159265358 and the charge is 0.000000000160217", None),
        ("Convert 1011001110001111 to decimal", None),
        ("The clock is 1000000000 Hz, or 1 000 000 000 Hz", None),
        ("Compare sizes 0402 0603 0805 1206 for the years 2023 2024 2025 2026", None),
        ("The log says 2026-12-23 10:00:00 and 192.168.10.25", None),
    ]
    correct = 0
    for message, expected in tests:
        masked, counts = mask_personal_data(message)
        ok = masked == (expected or message)  # None means: no change expected
        correct += ok
        print("OK   " if ok else "WRONG", masked, counts)
    print(f"{correct}/{len(tests)} correct")
    print("Known failure, not masked:", mask_personal_data("My number is zero six, 12 34 56 78")[0])
