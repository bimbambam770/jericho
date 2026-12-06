# Agent Instructions

## Response Language Rule
- **Always respond in English only.** Regardless of the language used in the prompt (Hebrew or otherwise), all terminal output, commentary, explanations, and messages to the user must be written in English.

## Code Files Location
- Any new code files or scripts should always be placed in the `bin/` directory.

## Typography and Markup Rule
- **No Consecutive Markup Characters:** Never use consecutive markup characters such as `**`, `__`, `***`, `””`, `««`, or `""` in the story or generated text.
- **Punctuation Inside Speech/Thoughts:** 
  * All punctuation belonging to or terminating speech or thoughts (including commas before dialogue tags, periods, question marks, and exclamation marks) sits **inside** the delimiter (e.g. `”בואי הנה,“ אמרה.` or `«זה כאב,» חשבה.`, `”צעקה!“`, `”האמנם?“`, `«זה כאב...»`, `”סוגו לאחוריכם!“`).
  * Terminal periods closing spoken dialogue or thoughts sit inside the delimiter without a duplicate outer period (e.g. `”...הוא.“` or `«...הוא.»`).
- **No Em Dashes (מקף ארוך / קו מפריד ארוך):** Never use em dashes (`—`) in story text, dialogue, narrative prose, or generated content. Always use a standard hyphen/dash (`-`) instead.

## Authentic Prose & Anti-Uncanny-Valley Rules
- **No Machine Tells or English Calques:** Never use AI cliché markers in Hebrew prose (e.g. *”מארג“*, *”אבן פינה“*, *”פסיפס“*, *”ראוי לציין“*, *”יתרה מזאת“*, *”בהקשר זה“*, *”מספק בהירות“*, *”משחק תפקיד“*, *”לנווט את“*).
- **Anti-Superlative & Single-Modifier Discipline (איסור סופרלטיבים כפולים):**
  * Never stack two or more intensifying adjectives on a single noun (banned: *”חום לוהט ופראי“*, *”כניעה עמוקה, פראית ומוחלטת“*, *”עוצמה עצומה ואדירה“*). Limit nouns to at most one concrete, sensory modifier.
  * Ban absolutist filler idioms and rhetorical amplifiers: *”במלוא [עוצמתו / כוחו / תפארתו / קומתו]“*, *”עד אפס מקום“*, *”ללא שמץ“*, *”ללא רחמים“*, *”באבחה אחת“*.
  * Throttle *”בבת אחת“* to a strict maximum of once per chapter; replace repetitions with direct mechanical actions or somatic pauses.
  * Ground physical scale in biological reflex (pulse, respiration, muscle contraction) rather than evaluative adjectives (*לוהט*, *עצום*, *אדיר*, *פראי*).
- **Rhythmic Burstiness (Gary Provost Principle):** Vary sentence length dynamically. Never chain sentences of identical length; alternate between short staccato sentences (1-4 words) and expansive sensory sentences (25-45 words).
- **Anti-Closure & Asymmetry:** Never end scenes with neat summaries or moral resolution (*”לסיכום“*, *”בסופו של דבר“*). Stop abruptly at dramatic peaks or unresolved physical tension. Avoid diplomatic false balance.

## Floating Image Header Rule
- *Sticky Image Header:* When images are included in the reading interface, the image carousel or header must remain sticky and float at the top of the page (`position: sticky; top: 0;`), enabling the reader to navigate through the text while keeping the image in view.

## Autonomous Chapter Routing
- When asked to update, inspect, or write any chapter, consult [README.md](file:///sdcard/ReadEra/Backups/Jericho/README.md) for the full mapping matrix.
- Automatically load the target chapter from `story/`, the arc outline from `seed/03_PLOT_STRUCTURE/chapter_arcs_00_to_15.md`, character dossiers from `seed/01_CHARACTERS/`, and continuity state from `seed/04_CONTINUITY_LEDGER.md`.
- **Synchronize README Matrix on Story Structure Changes:** Whenever a chapter is added, removed, renumbered, or reordered in `story/`, immediately update the Autonomous Chapter Routing Matrix in [README.md](file:///sdcard/ReadEra/Backups/Jericho/README.md) to keep it in sync with the canonical story files.

## Mandatory Publication Rule
- **Always Publish After Story Updates:** Whenever any chapter file in `story/` or story text is modified, created, or polished, always run `bash bin/release.sh` from the project root at the conclusion of the task to validate all rules, synchronize `index.html`, `page*.html`, and `rahav_ritual_story.docx`, and verify the publication test suite.

## Story Editing & Prompt Adaptation Rule
- **Process, Never Copy Verbatim:** When given a story editing or scene-writing prompt, always extract the spirit, dramatic intent, and plot/sensory beats of the instructions and adapt them into the narrative's literary Hebrew prose and `seed/00_ENGINE_RULES.md` constraints. Never copy prompt phrasing word-for-word.

