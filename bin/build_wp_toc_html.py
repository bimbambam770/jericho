import os
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYNOPSES_FILE = os.path.join(ROOT, "seed", "03_PLOT_STRUCTURE", "chapter_synopses.json")
COVER_IMG = "https://bimbambam770.wordpress.com/wp-content/uploads/2026/10/ch00-0001-jericho-aerial-2.webp"

def build_master_toc_html(chapters):
    synopses = {}
    if os.path.exists(SYNOPSES_FILE):
        with open(SYNOPSES_FILE, "r", encoding="utf-8") as f:
            raw_syn = json.load(f)
            synopses = {int(k): v for k, v in raw_syn.items()}

    rows_html = []
    for ch in chapters:
        num = ch["num"]
        desc = synopses.get(num, "")
        badge_text = "פתיחה" if num == 0 else ("סיום" if num == 24 else f"פרק {num}")
        rows_html.append(f"""    <div class="jericho-chapter-row" style="background:#ffffff;border:1px solid #ebdccb;border-right:6px solid #8e1b24;border-radius:8px;padding:20px 24px;box-shadow:0 3px 10px rgba(0,0,0,0.03);margin-bottom:16px;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:10px;margin-bottom:8px;">
        <a href="{ch['url']}" style="font-size:1.35rem;font-weight:800;color:#70131b;text-decoration:none;">{ch['title']}</a>
        <span style="font-family:'Heebo',Arial,sans-serif;font-size:0.85rem;font-weight:600;color:#8e6b53;background:#f7ede2;padding:3px 12px;border-radius:12px;">{badge_text}</span>
      </div>
      <p style="font-size:1.08rem;line-height:1.7;color:#44372e;margin:0;font-weight:400;">{desc}</p>
    </div>""")

    grid_content = "\n".join(rows_html)

    return f"""<div class="jericho-portal-root" dir="rtl" style="direction:rtl;text-align:right;font-family:'Frank Ruhl Libre','David','Times New Roman',serif;color:#2b231d;background-color:#fbf9f5;padding:0;margin:0 auto;max-width:900px;line-height:1.8;">

  <div style="position:relative;background:#14080a;border-radius:12px;overflow:hidden;box-shadow:0 10px 30px rgba(0,0,0,0.22);margin-bottom:40px;">
    <div style="position:relative;width:100%;max-height:480px;overflow:hidden;">
      <img src="{COVER_IMG}" alt="יריחו הכנענית – שילוש הבשר" style="width:100%;height:auto;max-height:480px;object-fit:cover;display:block;opacity:0.88;filter:contrast(1.08) brightness(0.95);" />
    </div>
    <div style="padding:35px 30px 40px 30px;background:linear-gradient(180deg, rgba(20,8,10,0.85) 0%, rgba(20,8,10,0.98) 100%);text-align:center;color:#f5eedf;">
      <span style="display:inline-block;background:rgba(184, 41, 55, 0.25);border:1px solid rgba(220, 80, 90, 0.45);color:#f3a6ad;font-family:'Heebo',Arial,sans-serif;font-size:0.85rem;letter-spacing:2px;padding:4px 16px;border-radius:20px;margin-bottom:16px;font-weight:600;">רומן היסטורי פולחני</span>
      <h1 style="font-size:3.2rem;font-weight:900;color:#ffffff;margin:0 0 10px 0;letter-spacing:-1px;line-height:1.15;text-shadow:0 2px 10px rgba(0,0,0,0.5);">שילוש הבשר</h1>
      <p style="font-size:1.45rem;font-weight:500;color:#deb887;margin:0 0 18px 0;letter-spacing:0.5px;">סודות כנען ונפילת יריחו | ליל עשתורת</p>
      <div style="width:140px;height:3px;background:linear-gradient(90deg, transparent, #b82937, transparent);margin:0 auto 22px auto;"></div>
      <p style="font-size:1.18rem;line-height:1.8;color:#e4d8c7;max-width:720px;margin:0 auto 25px auto;font-weight:400;">
        יריחו, כנען — כ-1350 לפנה״ס. בין חומות האבן המבוצרות, בורות המים האפלים ולשכות הקטורת, נפרש פולחן הפריון העתיק של עשתורת. עלילה סוחפת של יצר גולמי, מאבקי שררה, תשוקה סומאטית והישרדות בטרם תבקע תרועת השופרות את סכר החומות.
      </p>
      <div style="display:flex;justify-content:center;gap:25px;font-family:'Heebo',Arial,sans-serif;font-size:0.95rem;color:#b5a28c;border-top:1px solid rgba(222, 184, 135, 0.2);padding-top:18px;flex-wrap:wrap;">
        <span>✦ אפוס שלם ב-25 פרקים</span>
        <span>✦ יריחו הכנענית ערב הכיבוש</span>
        <span>✦ קריאה רציפה למבוגרים (18+)</span>
      </div>
    </div>
  </div>

  <div style="text-align:center;margin:45px 0 25px 0;">
    <h2 style="font-size:1.85rem;font-weight:800;color:#5c1219;margin:0 0 8px 0;">תוכן העניינים ופרקי היצירה</h2>
    <p style="font-family:'Heebo',Arial,sans-serif;font-size:1.05rem;color:#6d5b4e;margin:0;">סדר הקריאה הכרונולוגי המלא — לחצו על שם הפרק לקריאה ישירה</p>
  </div>

  <div style="display:flex;flex-direction:column;gap:16px;margin-bottom:50px;">
{grid_content}
  </div>

  <div style="background:#201315;border-radius:10px;padding:30px 20px;text-align:center;color:#bfb2a3;font-family:'Heebo',Arial,sans-serif;font-size:0.95rem;margin-top:50px;">
    <p style="font-weight:600;color:#deb887;font-size:1.05rem;margin:5px 0;">יריחו הכנענית — תקופת הברונזה המאוחרת (כ-1350 לפנה״ס)</p>
    <p style="margin:5px 0;">כל הזכויות שמורות למחבר. היצירה כוללת תכנים פולחניים וסומאטיים ומיועדת לקריאה מגיל 18 ומעלה בלבד.</p>
  </div>

</div>
"""
