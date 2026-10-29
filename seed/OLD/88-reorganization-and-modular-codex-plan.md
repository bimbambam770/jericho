# Reorganization Action Plan: Modular Codex Architecture & Ref Asset Consolidation

This document evaluates the proposed modular codex architecture (Files 00 through 05) and establishes a phased action plan to transition the project without breaking existing pipelines.

---

## 1. Architectural Evaluation: Strengths, Potential Conflicts, and Enhancements

### 1.1 Key Strengths of the Proposed Architecture
- *Surgical Token Economy:* Splitting the massive, monolithic codex (`seed/22-bible-characters-settings.md`, ~67 KB) into focused components (`01_CHARACTERS/`, `02_WORLD_SETTING/`, `04_CONTINUITY_LEDGER.md`) drastically lowers prompt token consumption and prevents context saturation during drafting.
- *Deterministic Pre-Flight QA:* Requiring `<pre_flight_inspection>` before prose generation forces the model to audit POV discipline, somatic markers, emotional chords, and continuity before outputting narrative.
- *Bimodal Operation (Modes A and B):* Standardizes instructions whether an author is polishing an existing scene draft (somatic deepening, subtext sharpening) or developing a concept from scratch.
- *Strict Continuity Ledger (`04_CONTINUITY_LEDGER.md`):* Provides an unambiguous state machine tracking active physical injuries, binds, clothing states, and room objects after every scene.

### 1.2 Critical Conflicts & Project-Specific Harmonization
1. *Punctuation Delimiter Conflict (High Priority):*
   - *Proposed Template:* Instructed placing punctuation inside quotation delimiters (e.g. putting a period before the closing delimiter).
   - *Project Rule (`AGENTS.md` / `GEMINI.md`):* Strictly forbids trailing punctuation inside speech or thought delimiters (must be `”עצור כאן“` and `«אסור לו לדעת»`).
   - *Resolution in Plan:* Engine 00 must explicitly adopt the project rule: zero trailing punctuation before closing speech/thought delimiters.
2. *Consecutive Markup Rule (Rule 00):*
   - Engine guidelines and markdown files must continue strictly forbidding consecutive markdown tokens (such as double asterisks, double underscores, or double quotation marks). Single asterisk formatting (`*text*`) and single quotes (`'term'`) remain mandatory.
3. *Jericho-Specific World Anchor & Names Integration:*
   - The generic `00_ENGINE_RULES.md` must incorporate the Late Bronze Age Jericho anachronism prohibitions and the Northwest Semitic naming rules (first appearance with *niqqud*, subsequent instances unvocalized).
4. *Script Automation & Build Pipeline Compatibility:*
   - Scripts in `bin/` (such as `bin/publish.py` and `bin/cleanup_codex.py`) currently look for files in `story/` and `seed/`. The reorganization must ensure build tools remain fully operational without path breakage.

---

## 2. Directory Structure Blueprint

The target directory structure under `seed/` and `ref/` is designed as follows:

```text
Jericho/
├── seed/
│   ├── 00_ENGINE_RULES.md               # Core System Prompt with Jericho rules & Rule 00
│   ├── 01_CHARACTERS/                   # Dedicated character dossiers
│   │   ├── char_template.md             # Blank archetype card
│   │   ├── rahabatu.md                  # Rahabat dossier
│   │   ├── naamatu.md                   # Naamat dossier
│   │   ├── tirsatu.md                   # Tirsat dossier
│   │   ├── tamrat.md                    # Tamrat dossier
│   │   ├── ginnat.md                    # Ginnat dossier
│   │   ├── labatu.md                    # Labat dossier
│   │   ├── rumaya.md                    # Rumaya dossier
│   │   ├── shipra.md                    # Shiphrah dossier
│   │   ├── yadidatu.md                  # Yadidat dossier
│   │   ├── mi_ka_ilatu.md               # Mi-ka-Ilat dossier
│   │   ├── luisa.md                     # Luisa dossier
│   │   ├── clover.md                    # Clover dossier
│   │   ├── the_bull.md                  # The Bull dossier
│   │   ├── the_wolf.md                  # The Wolf dossier
│   │   ├── the_bear.md                  # The Bear dossier
│   │   └── secondary_cast.md            # Ashbaal, Prince, Shulamit, Haggit, etc.
│   ├── 02_WORLD_SETTING/                # Spatial and cultural anchors
│   │   ├── loc_template.md              # Blank spatial anchor card
│   │   ├── temple_courtyard_altar.md    # The central courtyard & altar-bed
│   │   ├── temple_vaults_cells.md       # Vaults, cells, and corridors
│   │   ├── purification_bath.md         # Southern spring pool & cooling bath
│   │   ├── upper_quarters_wall_room.md  # Rahabat's room in the city wall
│   │   ├── eastern_harem_palace.md      # Ginnat's quarters & palace wing
│   │   ├── western_gate_tavern.md       # Gate, market, and tavern
│   │   ├── jericho_oasis_world_anchor.md # Bronze Age pantheon, diet, architecture
│   │   └── anachronism_prohibitions.md  # Categorical prohibition matrix
│   ├── 03_PLOT_STRUCTURE/               # Master causational outline
│   │   ├── master_causational_outline.md # Complete macro beat outline (therefore/but)
│   │   └── chapter_arcs_00_to_11.md     # Specific scene breakdown per chapter
│   ├── 04_CONTINUITY_LEDGER.md          # Live state tracker across chapters
│   ├── 05_SCENE_INJECTION.md            # Standard prompt payload template
│   ├── 88-reorganization-and-modular-codex-plan.md # This action plan
│   └── OLD/                             # Archived legacy monolithic codices
└── ref/                                 # Consolidated visual & character reference library
    ├── characters/
    │   ├── rahabatu/                    # Formerly ref/rahav/
    │   ├── naamatu/                     # Formerly ref/naama/
    │   ├── tirsatu/                     # Formerly ref/tirzah/
    │   ├── tamrat/                      # Formerly ref/diklah/
    │   ├── ginnat/                      # Formerly ref/janine/
    │   ├── labatu/                      # Formerly ref/houston / (trailing space fixed)
    │   ├── rumaya/                      # Formerly ref/romi/
    │   ├── shipra/                      # Formerly ref/shiphrah/
    │   ├── yadidatu/                    # Formerly ref/yedida/
    │   ├── mi_ka_ilatu/                 # Formerly ref/michaela/
    │   ├── luisa/                       # Consolidated from ref/luisa & root folder
    │   ├── clover/                      # Consolidated from ref/clover & root folder
    │   ├── bull/                        # ref/bull/
    │   ├── wolf/                        # ref/wolf/ (including danny-d references)
    │   ├── bear/                        # ref/bear/
    │   └── unnamed_servant/             # Formerly ref/unnamed/
    └── locations/                       # Architectural and setting references
        ├── temple_altar/
        ├── city_walls_gate/
        └── underground_cells/
```

---

## 3. Step-by-Step Implementation Action Plan

### Phase 1: Engine Rules and Templates Preparation
1. *Draft `seed/00_ENGINE_RULES.md`:*
   - Merge the proposed prompt architecture with the project's strict rules:
     - No consecutive markup characters (no double asterisks, double quotes, or double underscores).
     - Strict no-trailing punctuation in quotes (`”speech“`, `«thought»`).
     - Ancient Northwest-Semitic names with first-occurrence *niqqud* rule.
     - Bronze Age Jericho anachronism prohibitions (no iron weapons, no coins, etc.).
     - Hebrew anatomy gender agreement rules.
     - Mandatory `<pre_flight_inspection>` block.
2. *Draft Archetype Templates:*
   - Create `seed/01_CHARACTERS/char_template.md`.
   - Create `seed/02_WORLD_SETTING/loc_template.md`.
   - Create `seed/05_SCENE_INJECTION.md`.

### Phase 2: Extraction and Decomposition of Monolithic Files
1. *Deconstruct Character Dossiers (`seed/01_CHARACTERS/`):*
   - Extract individual character dossiers from `seed/22-bible-characters-settings.md` (Column 2) and `seed/33-character-lore-impact-blueprint.md` into dedicated markdown files for all 15+ characters.
   - Maintain the updated archaic Semitic names with vocalization headers.
2. *Deconstruct Spatial & Lore Anchors (`seed/02_WORLD_SETTING/`):*
   - Extract locations from `seed/22-bible-characters-settings.md` (Column 3) into dedicated location files.
   - Extract the World Anchor (Pantheon, Diet, Drinks/Medicine, Materials, Anachronisms) from `seed/11-lore-jericho.md` and Column 5 into `jericho_oasis_world_anchor.md`.
3. *Extract Causational Plot Outline (`seed/03_PLOT_STRUCTURE/`):*
   - Formalize the 12-chapter arc using the "therefore / but" causational syntax in `master_causational_outline.md`.
4. *Initialize Continuity Ledger (`seed/04_CONTINUITY_LEDGER.md`):*
   - Initialize the ledger based on the Cross-Chapter Ledger table in `seed/22-bible-characters-settings.md` (Column 4).

### Phase 3: Reference Library (`ref/`) Consolidation and Normalization
1. *Clean Directory Names:*
   - Rename `'houston '` to `labatu` (eliminating the illegal trailing whitespace).
   - Rename `diklah` to `tamrat`.
   - Rename `janine` to `ginnat`.
   - Rename `romi` to `rumaya`.
   - Rename `tirzah` to `tirsatu`.
   - Rename `yedida` to `yadidatu`.
   - Rename `rahav` to `rahabatu`.
   - Rename `naama` to `naamatu`.
   - Rename `unnamed` to `unnamed_servant`.
2. *Consolidate Stray Root Folders:*
   - Relocate files from the root folder `'luisa and clover/'` into `ref/characters/luisa/` and `ref/characters/clover/`.
   - Ensure all image paths in `images/manifest.json` remain valid or are updated if references were altered.

### Phase 4: Archival and Pipeline Verification
1. *Archive Legacy Monolithic Files:*
   - Move old monolithic files (`seed/00-erotica-engine.md`, `seed/11-lore-jericho.md`, `seed/22-bible-characters-settings.md`, `seed/33-character-lore-impact-blueprint.md`) into `seed/OLD/` for complete revision history preservation.
2. *Pipeline Audit:*
   - Verify `bin/publish.py` runs without errors.
   - Run linter check on all generated markdown files to verify strict adherence to Rule 00 (zero instances of double asterisks, double quotes, or double underscores).

---

## 4. Verification & Quality Gates

| Gate | Check Criteria | Tool / Command |
|---|---|---|
| Gate 1: Typography Linter | Zero occurrences of double asterisks, double quotes, or double underscores across all files | Python scanning script |
| Gate 2: Punctuation Linter | Zero trailing punctuation before closing speech/thought markers | Regex check on story/lore files |
| Gate 3: File System Integrity | No directories with trailing spaces (`houston `) or loose root folders | Shell verification (`ls -d ref/*`) |
| Gate 4: Build Stability | Successful HTML generation (`index.html` through `page7.html`) and DOCX compilation | `python3 bin/publish.py` |
| Gate 5: Continuity Audit | State in `04_CONTINUITY_LEDGER.md` aligns with Chapter 11 ending state | Manual inspection against `11-epilogue.md` |
