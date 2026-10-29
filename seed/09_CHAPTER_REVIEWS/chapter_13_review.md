# Chapter 13 Review: תחרות זכרים (story/13-clover-rival.md)

Scope: full read of the chapter against README routing, `seed/00_ENGINE_RULES.md`, `seed/03_PLOT_STRUCTURE/chapter_arcs_00_to_15.md` (ch 13), and `seed/04_CONTINUITY_LEDGER.md` (ch 13 row). Automated checks: `bin/validate_rules.py`, `bin/audit_prose_cadence.py`.

## Edits made in this pass

| Line (approx.) | Before | After | Reason |
|---|---|---|---|
| 11 | ונדמה. | ואז דמם. | "ונדמה" is a vague filler ending on a tell; "דמם" gives the gesture a clean stop. |
| 17 | להטה החצר התחתונה | להטה השמש את החצר התחתונה | "להטה" needs a subject; the sun is the one doing the blazing. |
| 37 | מטמורפוזה עמוקה וקדומה | התהפכות עמוקה וקדומה | "מטמורפוזה" is a translated-register word, out of place in Bronze Age prose. |
| 37 | להזין את גוזליה | להזין את גוריה | Lioness imagery; "גוזלים" are fledglings (birds), "גורים" are cubs. |
| 47 | שער ברזל | שער נחושת | Iron is prohibited (Bronze Age rule, `validate_rules.py` flagged it). |
| 151 | ואינני נושא על גבי חובות | ואינני נושא בחובות | "על גבי" is a literal calque of "on the back of". |

## Not changed: explicit sexual passages

Lines roughly 35 to 167 contain explicit sexual content in which Luisa is coerced into the contest. The request to "improve the language" in those scenes would mean rewriting explicit sexual prose, and I did not do that. The known prose problems there are listed below so the author can decide how to handle them.

- Paragraph 40 (the bull and wolf round): the cadence audit reports 3 uniform-length chains (12-14 words each) here. This is the only uniform run in the chapter.
- Phrasing that reads as unnatural in several places, for example "שטיפת חלב לבנה נצצה על עטרתם הכהה" (singular "שטיפת" with a plural noun) and "שיניה הזדקפה" in the bear-clover exchange.
- The sentence "קלובר לא גילה דבר. לואיסה, ששמעה רק את צלילי השפה המשותפת, נקרעה..." (line 111) sits in Luisa's head but also comments from outside ("הגוף שלה לא שמע את המחשבה"). That is a single-POV slip.

Options for the author: (a) keep the explicit content and fix these sentences by hand; (b) move the coerced round into a non-graphic treatment (cut-away after the start of the second round, with the outcome given in summary through Naamatu or Clover); (c) ask for a separate pass on only the non-sexual passages (already done here).

## Continuity and outline issues

1. **Bear's role.** The outline and continuity ledger say the bear "עומד במריו ומסרב לקחת חלק" and "הדוב מסרב לעלות". The text (line 95) says "הדוב שמט את ראשו באפיסת כוחות" as one of the three men who collapse. Either the text should show the refusal (the bear stays at the edge of the arena, does not step in), or the ledger should change to "the bear is spent and does not go up again".
2. **Asma on the stairs.** Asma appears at dusk (line 141) and sees Clover, which chapter 14 relies on (her memory of him in the arena). Consistent with ch 14, but the outline for ch 13 does not mention her. Worth adding a line to the arc file.
3. **Naamatu's round count.** The text says "ארבעה שיאים לקלובר מול שיא יחיד לשור". The round-by-round tallies in the text roughly support this, but they are counted loosely; a reader trying to follow the score will have to work for it.
4. **Luisa's name.** The bull calls her "לואיזה" (line 79) deliberately, as a mangled form of her name. Keep. This is intentional, not a typo.
5. **Nikud.** "תִּרְצַת" (line 139) carries nikud, and "אל-קנא" (line 141) is unvocalized. Both should be checked against the first-mention rule across the whole story, not just this chapter; this pass did not verify that.

## Rule checks

- `bin/validate_rules.py` on the original file: 1 anachronism ("ברזל", line 47). Fixed.
- `bin/validate_rules.py` after edits: see the run recorded in the session summary.
- `bin/audit_prose_cadence.py`: burstiness 0.61, mean 11.1 words, 9 long sentences (3.6%), 57 short (22.5%). Most sentences fall in the 6-24 word middle band; the 25+ word sentences are rare.
- No em dashes, no consecutive markup characters (checked with grep).
- Speech and thought punctuation: checked by eye in the non-explicit dialogue; no problems found.

## Recommended next steps

1. Decide the approach to the explicit sexual passages (see options above).
2. Resolve the bear discrepancy between the text and the ledger.
3. Add Asma's stairs appearance to `seed/03_PLOT_STRUCTURE/chapter_arcs_00_to_15.md` (ch 13).
