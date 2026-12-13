import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build_master_toc_html(chapters):
    rows_html = []
    for ch in chapters:
        title = ch["title"]
        url = ch["url"]

        rows_html.append(f"""    <li style="list-style:none;list-style-type:none;margin:0 0 8px;background:#241814;border:1px solid #3D2A22;border-radius:8px;">
      <a href="{url}" style="display:flex;justify-content:space-between;align-items:center;gap:12px;padding:13px 16px;font-family:'Noto Sans Hebrew','Rubik',system-ui,-apple-system,sans-serif;font-size:clamp(1rem,1.8vw,1.1rem);font-weight:600;line-height:1.5;color:#E0A958;text-decoration:none;">
        <span>{title}</span>
        <span aria-hidden="true" style="color:#D46A52;font-size:0.95rem;flex-shrink:0;">←</span>
      </a>
    </li>""")

    list_content = "\n".join(rows_html)
    chapter_count = len(chapters)

    html_out = f"""<div class="jericho-ritual-toc alignfull" dir="rtl" lang="he" style="direction:rtl;text-align:right;background-color:#1A110E;color:#F4E8D6;font-family:'Noto Sans Hebrew','Rubik',system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;box-sizing:border-box;overflow-wrap:break-word;margin-left:calc(-1 * var(--wp--style--root--padding-left, 0px));margin-right:calc(-1 * var(--wp--style--root--padding-right, 0px));padding:clamp(18px,3.4vw,32px) clamp(16px,4vw,26px);line-height:1.85;">

  <div style="max-width:960px;width:100%;margin:0 auto;box-sizing:border-box;">
    <header style="text-align:right;padding:0 0 22px;border-bottom:1px solid #3D2A22;margin-bottom:24px;">
      <h1 style="font-family:'Noto Sans Hebrew','Rubik',system-ui,-apple-system,sans-serif;font-size:clamp(1.85rem,3.8vw,2.5rem);font-weight:800;color:#E0A958;margin:0 0 8px;line-height:1.25;">שילוש הבשר</h1>
      <p style="font-family:'Noto Sans Hebrew','Rubik',system-ui,-apple-system,sans-serif;font-size:clamp(0.95rem,1.8vw,1.08rem);color:#C4AE96;margin:0;line-height:1.5;">סודות כנען ונפילת יריחו (1350 לפנה״ס)</p>
    </header>

    <p style="font-family:'Noto Sans Hebrew','Rubik',system-ui,-apple-system,sans-serif;font-size:clamp(0.98rem,1.7vw,1.08rem);line-height:1.85;color:#F4E8D6;margin:0 0 28px;text-align:right;background:#241814;padding:16px 18px;border-radius:8px;border:1px solid #3D2A22;">
      רומן היסטורי-פולחני בן {chapter_count} פרקים. ליל עשתורת, יצר קדום, ומאבקי שררה בין כוהנות המקדש לשבויים בעיר יריחו ערב בקיעת החומות.
    </p>

    <ul style="list-style:none;list-style-type:none;padding:0;margin:0 0 36px;">
{list_content}
    </ul>

    <footer style="text-align:right;padding:16px 0 4px;border-top:1px solid #3D2A22;color:#C4AE96;font-family:'Noto Sans Hebrew','Rubik',system-ui,-apple-system,sans-serif;font-size:0.88rem;line-height:1.6;">
      קריאה למבוגרים בלבד (18+) · כל הזכויות שמורות
    </footer>
  </div>

</div>"""
    return html_out
