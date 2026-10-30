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
        rows_html.append(f"""    <div class="jericho-chapter-row">
      <div class="jericho-row-header">
        <a href="{ch['url']}" class="jericho-ch-link">{ch['title']}</a>
        <span class="jericho-ch-badge">{badge_text}</span>
      </div>
      <p class="jericho-ch-desc">{desc}</p>
    </div>""")

    grid_content = "\n".join(rows_html)

    return f"""<!-- WP MASTER COVER PAGE -->
<style>
@import url('https://fonts.googleapis.com/css2?family=Frank+Ruhl+Libre:wght@400;500;700;800;900&family=Heebo:wght@300;400;500;600;700&display=swap');

.jericho-portal-root {{
  direction: rtl;
  text-align: right;
  font-family: 'Frank Ruhl Libre', 'David', 'Times New Roman', serif;
  color: #2b231d;
  background-color: #fbf9f5;
  padding: 0;
  margin: 0 auto;
  max-width: 900px;
  line-height: 1.8;
}}

.jericho-hero-card {{
  position: relative;
  background: #14080a;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 10px 30px rgba(0,0,0,0.22);
  margin-bottom: 40px;
}}

.jericho-hero-img-wrap {{
  position: relative;
  width: 100%;
  max-height: 480px;
  overflow: hidden;
}}

.jericho-hero-img {{
  width: 100%;
  height: 100%;
  max-height: 480px;
  object-fit: cover;
  display: block;
  opacity: 0.88;
  filter: contrast(1.08) brightness(0.95);
}}

.jericho-hero-overlay {{
  padding: 35px 30px 40px 30px;
  background: linear-gradient(180deg, rgba(20,8,10,0.85) 0%, rgba(20,8,10,0.98) 100%);
  text-align: center;
  color: #f5eedf;
}}

.jericho-badge {{
  display: inline-block;
  background: rgba(184, 41, 55, 0.25);
  border: 1px solid rgba(220, 80, 90, 0.45);
  color: #f3a6ad;
  font-family: 'Heebo', sans-serif;
  font-size: 0.85rem;
  letter-spacing: 2px;
  text-transform: uppercase;
  padding: 4px 16px;
  border-radius: 20px;
  margin-bottom: 16px;
  font-weight: 600;
}}

.jericho-main-title {{
  font-size: 3.2rem;
  font-weight: 900;
  color: #fff;
  margin: 0 0 10px 0;
  letter-spacing: -1px;
  line-height: 1.15;
  text-shadow: 0 2px 10px rgba(0,0,0,0.5);
}}

.jericho-subtitle {{
  font-size: 1.45rem;
  font-weight: 500;
  color: #deb887;
  margin: 0 0 18px 0;
  letter-spacing: 0.5px;
}}

.jericho-divider-line {{
  width: 140px;
  height: 3px;
  background: linear-gradient(90deg, transparent, #b82937, transparent);
  margin: 0 auto 22px auto;
}}

.jericho-lead-text {{
  font-size: 1.18rem;
  line-height: 1.8;
  color: #e4d8c7;
  max-width: 720px;
  margin: 0 auto 25px auto;
  font-weight: 400;
}}

.jericho-meta-strip {{
  display: flex;
  justify-content: center;
  gap: 25px;
  font-family: 'Heebo', sans-serif;
  font-size: 0.95rem;
  color: #b5a28c;
  border-top: 1px solid rgba(222, 184, 135, 0.2);
  padding-top: 18px;
  flex-wrap: wrap;
}}

.jericho-section-heading {{
  text-align: center;
  margin: 45px 0 25px 0;
}}

.jericho-section-heading h2 {{
  font-size: 1.85rem;
  font-weight: 800;
  color: #5c1219;
  margin: 0 0 8px 0;
}}

.jericho-section-heading p {{
  font-family: 'Heebo', sans-serif;
  font-size: 1.05rem;
  color: #6d5b4e;
  margin: 0;
}}

.jericho-chapter-grid {{
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-bottom: 50px;
}}

.jericho-chapter-row {{
  background: #ffffff;
  border: 1px solid #ebdccb;
  border-right: 5px solid #8e1b24;
  border-radius: 8px;
  padding: 18px 22px;
  box-shadow: 0 3px 10px rgba(0,0,0,0.03);
  transition: all 0.25s ease;
  display: flex;
  flex-direction: column;
  gap: 6px;
}}

.jericho-chapter-row:hover {{
  border-color: #8e1b24;
  box-shadow: 0 6px 20px rgba(142, 27, 36, 0.12);
  transform: translateY(-2px);
  background: #fffdfa;
}}

.jericho-row-header {{
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 10px;
}}

.jericho-ch-link {{
  font-size: 1.35rem;
  font-weight: 800;
  color: #70131b;
  text-decoration: none;
  transition: color 0.2s ease;
}}

.jericho-ch-link:hover {{
  color: #b82937;
  text-decoration: underline;
}}

.jericho-ch-badge {{
  font-family: 'Heebo', sans-serif;
  font-size: 0.8rem;
  font-weight: 600;
  color: #8e6b53;
  background: #f7ede2;
  padding: 2px 10px;
  border-radius: 12px;
}}

.jericho-ch-desc {{
  font-size: 1.05rem;
  line-height: 1.65;
  color: #44372e;
  margin: 0;
  font-weight: 400;
}}

.jericho-footer-card {{
  background: #201315;
  border-radius: 10px;
  padding: 30px 20px;
  text-align: center;
  color: #bfb2a3;
  font-family: 'Heebo', sans-serif;
  font-size: 0.95rem;
  margin-top: 50px;
}}

.jericho-footer-card p {{
  margin: 5px 0;
}}

@media (max-width: 600px) {{
  .jericho-main-title {{ font-size: 2.3rem; }}
  .jericho-subtitle {{ font-size: 1.2rem; }}
  .jericho-chapter-row {{ padding: 15px; }}
  .jericho-ch-link {{ font-size: 1.2rem; }}
}}
</style>

<div class="jericho-portal-root">

  <div class="jericho-hero-card">
    <div class="jericho-hero-img-wrap">
      <img src="{COVER_IMG}" alt="יריחו הכנענית – שילוש הבשר" class="jericho-hero-img" />
    </div>
    <div class="jericho-hero-overlay">
      <span class="jericho-badge">רומן היסטורי פולחני</span>
      <h1 class="jericho-main-title">שילוש הבשר</h1>
      <p class="jericho-subtitle">סודות כנען ונפילת יריחו | ליל עשתורת</p>
      <div class="jericho-divider-line"></div>
      <p class="jericho-lead-text">
        יריחו, כנען — כ-1350 לפנה״ס. בין חומות האבן המבוצרות, בורות המים האפלים ולשכות הקטורת, נפרש פולחן הפריון העתיק של עשתורת. עלילה סוחפת של יצר גולמי, מאבקי שררה, תשוקה סומאטית והישרדות בטרם תבקע תרועת השופרות את סכר החומות.
      </p>
      <div class="jericho-meta-strip">
        <span>✦ אפוס שלם ב-25 פרקים</span>
        <span>✦ יריחו הכנענית ערב הכיבוש</span>
        <span>✦ קריאה רציפה למבוגרים (18+)</span>
      </div>
    </div>
  </div>

  <div class="jericho-section-heading">
    <h2>תוכן העניינים ופרקי היצירה</h2>
    <p>סדר הקריאה הכרונולוגי המלא — לחצו על שם הפרק לקריאה ישירה</p>
  </div>

  <div class="jericho-chapter-grid">
{grid_content}
  </div>

  <div class="jericho-footer-card">
    <p style="font-weight: 600; color: #deb887; font-size: 1.05rem;">יריחו הכנענית — תקופת הברונזה המאוחרת (כ-1350 לפנה״ס)</p>
    <p>כל הזכויות שמורות למחבר. היצירה כוללת תכנים פולחניים וסומאטיים ומיועדת לקריאה מגיל 18 ומעלה בלבד.</p>
  </div>

</div>
"""
