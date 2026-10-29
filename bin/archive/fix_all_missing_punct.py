import re
import glob

def fix_missing(text):
    # If a quote ends with a letter and is followed by a speech verb or narrative continuation
    # e.g.: ”טקסט“ פלטה -> ”טקסט,“ פלטה
    # e.g.: ”טקסט“ נחת -> ”טקסט,“ נחת
    # If it is at end of sentence/paragraph:
    # e.g.: ”טקסט“\n -> ”טקסט.“\n
    
    # Pattern: ”(content)“ followed by whitespace and dialogue verb
    # In Hebrew:
    text = re.sub(r'”([^”\n]+?[^\s.,!?…\u201c\u201d\u05f4\u00bb])”(\s+[א-ת])', r'”\1,“\2', text)
    text = re.sub(r'”([^”\n]+?[^\s.,!?…\u201c\u201d\u05f4\u00bb])“(\s+[א-ת])', r'”\1,“\2', text)

    # If at end of paragraph/line:
    text = re.sub(r'”([^”\n]+?[^\s.,!?…\u201c\u201d\u05f4\u00bb])”\s*$', r'”\1.“', text, flags=re.MULTILINE)
    text = re.sub(r'”([^”\n]+?[^\s.,!?…\u201c\u201d\u05f4\u00bb])“\s*$', r'”\1.“', text, flags=re.MULTILINE)

    # Thoughts:
    text = re.sub(r'«([^»\n]+?[^\s.,!?…»])»(\s+[א-ת])', r'«\1,»\2', text)
    text = re.sub(r'«([^»\n]+?[^\s.,!?…»])»\s*$', r'«\1.»', text, flags=re.MULTILINE)

    return text

files = sorted(glob.glob("story/*.md"))
for f in files:
    with open(f, "r", encoding="utf-8") as fp:
        original = fp.read()
    updated = fix_missing(original)
    if updated != original:
        with open(f, "w", encoding="utf-8") as fp:
            fp.write(updated)
        print(f"Updated missing in {f}")
    else:
        print(f"Clean: {f}")
