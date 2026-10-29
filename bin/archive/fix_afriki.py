import re

for filename in ['story/00-selection.md', 'story/09-mirbatu-vengeance.md']:
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()
    orig = content
    content = re.sub(r'מאפריקי הרחוקה', 'מנוביה הרחוקה', content)
    content = re.sub(r'מאפריקי', 'מנוביה', content)
    content = re.sub(r'פראי אפריקי', 'פראי נוביה', content)
    if content != orig:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Updated {filename}")
