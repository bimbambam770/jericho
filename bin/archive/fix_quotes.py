import re
import glob

def fix_content(text):
    # Fix rule text if present in pre-flight
    text = text.replace(
        "סימני פיסוק תמיד מחוץ למירכאות (”דיבור“, «מחשבה»).",
        "סימני פיסוק תמיד בתוך המירכאות (”דיבור,“ «מחשבה,»).",
    )

    # 1. Expressive marks (!, ?, ...) with outer dot or comma:
    # Example: !”. or !”., or !”, or ?”. or ?”,
    # In the new rule:
    # All punctuation belonging to or terminating speech/thoughts sits INSIDE the delimiter,
    # without a duplicate outer period or outer comma after ! or ?.
    # E.g.: ”צעקה!“ (no outer dot), ”צעקה!“ אמרה (no outer comma).
    text = re.sub(r'([!?…])([”״“»])[\.,]', r'\1\2', text)

    # 2. Text followed by closing quote and outer comma:
    # E.g.: מילה”, or מילה», -> מילה,“ or מילה,»
    text = re.sub(r'([^!?…\s.,\u201c\u201d\u05f4\u00bb])([”״“»]),', r'\1,\2', text)

    # 3. Text followed by closing quote and outer period:
    # E.g.: מילה”. or מילה». -> מילה.“ or מילה.»
    text = re.sub(r'([^!?…\s.,\u201c\u201d\u05f4\u00bb])([”״“»])\.', r'\1.\2', text)

    # 4. Clean up any accidental double commas/dots inside quotes if any:
    text = re.sub(r'([.,])\1([”״“»])', r'\1\2', text)

    return text

files = sorted(glob.glob("story/*.md"))
for f in files:
    with open(f, "r", encoding="utf-8") as fp:
        original = fp.read()
    updated = fix_content(original)
    if updated != original:
        with open(f, "w", encoding="utf-8") as fp:
            fp.write(updated)
        print(f"Updated {f}")
    else:
        print(f"No changes needed for {f}")
