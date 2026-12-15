# Full-story revision: 2026-10-21

> Historical snapshot: this pass covered the then-current 21-chapter order. In the current 25-chapter order, old chapters 19-20 are current chapters 20-21; current chapters 22-24 were added later. Chapter 19 (Nora) was revised separately on 2026-12-15. The chapter numbers and counts below are retained as historical record and are not current routing.

## Scope and recovery point

The pre-edit working tree was saved in commit `92eb1f1`, also retained on branch `backup/pre-story-revision-20261021`. This includes the user's pre-existing changes. The revision preserves all 21 canonical chapter filenames and their reading order.

This is an implemented non-graphic continuity and narrative-structure pass, not completion of the entire literary-polish plan. Explicit sexual passages, including coercive scenes, were not rewritten or intensified. Mechanical name and material corrections can affect those passages without changing their action. The remaining work below must not be described as completed.

## Chapter-by-chapter implementation

| Chapter | Implemented changes |
|---|---|
| 00 | Establish day-14 ceremony, provisioning and guard objectives; reconcile twenty captives into three ritual captives, one retained separately, and sixteen transferred; establish records and key custody. |
| 01 | Separate holding, supervised preparation, rest, and provisioning dates; give Tirsatu a concrete dispute over withheld oil and a recorded allocation. |
| 02 | Make supply pressure and official witnesses part of the ceremony; correct the lunar timing. |
| 03 | Assign timing, drum, and enforcement responsibilities; make Rahabatu's guard signal observable. |
| 04 | Connect crowd movement to an abandoned guard position and access gained by Naamatu's supporters. |
| 05 | Ground Rahabatu's decision in fear of bloodshed and divided guards; enact the broken drum; replace prophetic certainty with immediate orientation toward Labatu. |
| 06 | Preserve clothing and scarlet band; initiate supply reporting; use linen and a supported recovery position in the adjoining bath. |
| 07 | Place the encounter on day 16 after recovery; clarify the transition to Tirsatu; make the escape bargain conditional, include two companions, and withhold unverified guard timing. |
| 08 | Align with chapter 07 on day 16; distinguish authorized cleaning from overstaying; retain distrust and exit awareness; make the Bull's past a spoken disclosure rather than inaccessible interior narration. |
| 09 | Replace inaccessible husband fantasy with observable neglect; give Natanbaal's response an economic consequence through stopped deliveries. |
| 10 | Replace a title asserting conception with a fertility-watch title; place the empty supply cart on day 20; leave the outcome medically uncertain. |
| 11 | Count two attendants within the twenty armed personnel; expose the cost of diverted water-store guards; distinguish service authority from personal access and retain separate thresholds. |
| 12 | Set day 22, one day after the transfer; track the rear-market route, sealed perfume, and three private silver units separately. |
| 13 | Restrict Clover's service key and supervised movement; preserve the Bear's refusal; distinguish four clock intervals from the disputed score; give Tirsatu a separate reporting scene. |
| 14 | Expose incompatible escape promises; establish Asma's independent westbound personnel and deadline rather than simultaneous personal escort by Clover. |
| 15 | Present retirement as an immediate practical decision rather than guaranteed lifelong transformation; clarify Clover's access and responsibility for opening the way. |
| 16 | Tie the purchase to shortages and Naamatu's unauthorized commitment; correct payment direction; record custody and rations under her seal; identify the purchased men as adults. |
| 17 | Separate written movement permission, guard fees, and prize money; remove inaccessible Havatu interiority; establish return at midnight on day 28 and the delayed caravan's renewed gathering on day 29. |
| 18 | Give the investigation documents, testimony, and a next-day verification task; defer the report until night 30 and avoid an immediate blanket verdict. |
| 19 | Mark the flashback to dusk 29; retain Rahabatu's physical limitations; anchor and test the descent rope, retrieve it before dawn, and leave the scarlet band at the window. |
| 20 | Make shortages immediate; preserve the window marker; limit Kamaru claims to hearsay; carry records into a limited verdict; sustain Shipra's distrust; make household provisions, disability assistance, gate timing, and Clover's eastbound commitment concrete. |

## Cross-chapter changes

The causal outline, all-chapter arc table, continuity ledger, README routing, and character continuity sections now track the revised dates, access limits, possessions, payments, and knowledge sources. The legacy arc filename remains for compatibility, but covers chapters 00-20. Template guidance now points to the full matrix and requires one viewpoint per scene.

Name vocalization is normalized across the whole book rather than restarted in every chapter. Tests cover shared state, headings, ambiguous courtyard wording, aliases, foreign-name exceptions, and idempotence. Canonical story filenames are unchanged.

The publisher now preserves source scene separators as visible rules in both HTML and DOCX. It retains the sticky image header. No images were generated or replaced in this revision.

## Verification

- `python3 -m unittest discover -s bin -p 'test_*.py'`: eight passing tests.
- `python3 bin/apply_first_mention_nikud.py --check`: zero files pending normalization.
- `python3 bin/validate_rules.py`: all 21 story files pass the existing rule validator. This does not certify literary quality or every dialogue boundary.
- `python3 bin/publish.py`: rebuilt 11 reader pages, stylesheet, script, image manifest, and Word document from 21 chapters.
- Publication tests verify unique chapter coverage and element IDs, local navigation fragments, local assets, matching source/HTML/DOCX scene-break counts, DOCX archive integrity and chapter count, and sticky-header CSS.
- The cadence audit was run as an advisory check; uniform sentence chains remain. Its output is not a literary-quality certificate.
- No visual browser or interactive Word rendering check was performed.
- The publisher reported that `msoffcrypto` is unavailable, so the rebuilt Word document is unencrypted. Password protection is not verified or provided by this build.

## Remaining author-review work

1. Existing explicit passages retain viewpoint shifts, repetitive bodily description, and tonal or emotional shortcuts. The revised intended-POV map is a target, not proof that these passages satisfy it.
2. Chapter 13 still needs reconciliation of the declared 4-1 result against the narrated contest. Four clock intervals do not by themselves explain the scoring. The Bear's nonparticipation is now explicit.
3. Rumaya's bargain requires current guard timing to be verified before she supplies it. An enacted verification in chapter 20 remains missing; neither the dossier nor the ledger should treat her escape as accomplished.
4. Some existing coercive scenes still blur bodily response, consent, and trust. Non-graphic boundary and aftermath edits do not resolve every contradiction inside those scenes, especially chapters 01, 07-08, 13, 15, and 18.
5. Havatu's final political finding is now limited by evidence. The existing encounter in chapter 18 still needs an author-led review to ensure it is not read as automatically validating that finding.
6. Scene-level voice, rhythm, and sensory selection need a further literary pass. The automated checks cannot judge authentic Hebrew, emotional plausibility, or historical feasibility of every detail.
7. Older psychological and visual dossier sections remain background material. Their current continuity sections and the ledger take precedence where access, dates, or possessions conflict.

The final escape remains interrupted rather than certified successful. Do not infer off-page rescue, medical recovery, pregnancy, political absolution, or knowledge of Kamaru's private name from these revisions.
