import re

def fix_file(filepath, replacements):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    orig = content
    for old, new in replacements:
        content = re.sub(old, new, content)
    if content != orig:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Updated {filepath}")
    else:
        print(f"No changes in {filepath}")

# Fix Chapter 11
fix_file('story/11-janines-claim.md', [
    (r'חומת הברזל של נפשו', 'חומת הברונזה של נפשו'),
    (r'כריות משי סוריות', 'כריות פשתן סוריות רכות'),
    (r'כריות המשי', 'כריות הפשתן'),
    (r'המשי הכהה', 'הפשתן הכהה'),
    (r'כבלי המשי', 'חבלי הפשתן'),
    (r'זמבזי', 'נובי'),
    (r'הזמבזי', 'הנובי'),
    (r'שערה הבלונדיני המנוצה', 'שערה הבהיר והמנוצה'),
    (r'הבלונדיני', 'הזהוב')
])

# Fix Chapter 15
fix_file('story/15-niqqat-contest.md', [
    (r'בלפיתת ברזל', 'בלפיתת נחושת עזה'),
    (r'עד הפרוטה האחרונה', 'עד בצע הכסף האחרון')
])

# Fix Chapter 04
fix_file('story/04-thirst.md', [
    (r'פרוטה לפרוטה', 'בצע כסף למשנהו')
])

# Fix Chapter 13
fix_file('story/13-clover-rival.md', [
    (r'רשרוש משי', 'רשרוש פשתן דק'),
    (r'אספלט', 'חמר'),
    (r'נאבק חיפושית', 'נאבקה חיפושית')
])

# Fix Chapter 12
fix_file('story/12-shadmat-matar-perfume.md', [
    (r'כיסים מלאים כסף', 'שקיקי בד מלאי כסף'),
    (r'נִקַּת-בַּעְלַת מגְבָל', 'נִקַּת-עַזַּת מגְבָל')
])

# Fix Chapter 16
fix_file('story/16-havatu-audit.md', [
    (r'בפסי משי סמיכים', 'בפסי פשתן סמיכים'),
    (r'בכיסה ביד', 'בצרור חלציה ביד'),
    (r'בפקודת קמארו', 'בפקודת שר המרתף'),
    (r'מעל סמכותו של קמארו', 'מעל סמכותם של שרי המרתף')
])

# Fix Chapter 00
fix_file('story/00-selection.md', [
    (r'ובורית ריחנית', 'ובבדי פשתן נקיים'),
    (r'עשרה ימים אחריו יבוא יום כיפור הבשר', 'ארבעה-עשר ימים אחריו יבוא ליל כיפור הבשר'),
    (r'לשבעת ימים נוספים, עד ליל כיפור הבשר', 'לשבעת ימים נוספים בחצר, ויומיים של מנוחה וכלכלה עד ליל כיפור הבשר')
])

# Fix Chapter 08
fix_file('story/08-secret-in-cell.md', [
    (r'נשביתי בהיספניה הרחוקה', 'נשביתי באיים האגאיים הרחוקים')
])
