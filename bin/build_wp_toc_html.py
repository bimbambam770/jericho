import os
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def build_master_toc_html(chapters):
    rows_html = []
    for ch in chapters:
        title = ch["title"]
        url = ch["url"]
        
        rows_html.append(f"""    <li style="padding:12px 0;border-bottom:1px solid #ebdccb;">
      <a href="{url}" style="font-family:'Noto Sans Hebrew',system-ui,-apple-system,sans-serif;font-size:1.22rem;font-weight:700;color:#70131b;text-decoration:none;transition:color 0.2s;" onmouseover="this.style.color='#b82937'" onmouseout="this.style.color='#70131b'">{title}</a>
    </li>""")

    list_content = "\n".join(rows_html)

    html_out = f"""<div class="jericho-minimal-toc" dir="rtl" style="direction:rtl;text-align:right;font-family:'Noto Sans Hebrew',system-ui,-apple-system,sans-serif;color:#2b231d;max-width:680px;margin:0 auto;padding:20px 15px;line-height:1.6;">

  <header style="text-align:center;padding:20px 0 25px;border-bottom:1px solid #70131b;margin-bottom:25px;">
    <h1 style="font-family:'Noto Sans Hebrew',system-ui,-apple-system,sans-serif;font-size:2.5rem;font-weight:900;color:#70131b;margin:0 0 8px;letter-spacing:-0.5px;">שילוש הבשר</h1>
    <p style="font-family:'Noto Sans Hebrew',system-ui,-apple-system,sans-serif;font-size:1.15rem;color:#6b5a4d;margin:0;">סודות כנען ונפילת יריחו (1350 לפנה״ס)</p>
  </header>

  <p style="font-family:'Noto Sans Hebrew',system-ui,-apple-system,sans-serif;font-size:1.12rem;line-height:1.75;color:#3f342d;margin:0 0 30px;text-align:center;">
    רומן היסטורי פולחני בן 25 פרקים. ליל עשתורת, יצר קדום, ומאבקי שררה בין כוהנות המקדש לשבויים בעיר יריחו ערב בקיעת החומות.
  </p>

  <ul style="list-style:none;padding:0;margin:0 0 40px;">
{list_content}
  </ul>

  <footer style="text-align:center;padding:15px 0;border-top:1px solid #ebdccb;color:#a08f83;font-family:'Noto Sans Hebrew',system-ui,-apple-system,sans-serif;font-size:0.85rem;">
    קריאה למבוגרים (18+)
  </footer>

</div>"""
    return html_out
