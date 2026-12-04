# Pull and Continue Working on Jericho

This guide explains how to clone, update, and continue working on the **Jericho** story repository.

## 1. Clone the Repository (First Time)

```bash
git clone https://github.com/bimbambam770/jericho.git
cd jericho
```

> **Note:** Image files (`images/`, `ref/`, `*.png`, `*.jpg`, `*.jpeg`, `*.webp`, `*.gif`, `*.svg`) and binary build outputs (`*.docx`, `*.pdf`) are excluded via `.gitignore` and are not stored in Git.

## 2. Pull the Latest Changes

Before starting any new session, pull the latest commits from `main`:

```bash
git checkout main
git pull origin main
```

## 3. Create a Working Branch (Recommended)

```bash
git checkout -b feat/your-topic-name
```

## 4. Edit and Build

- Story chapters live in `story/` (see `README.md` for the full chapter routing matrix).
- Whenever any chapter file in `story/` or story text is modified, run the release script from the project root to validate all rules and synchronize `index.html`, `page*.html`, and `rahav_ritual_story.docx`:

```bash
bash bin/release.sh
```

## 5. Commit and Push Your Work

```bash
git status
git add -A
git commit -m "Describe your changes"
git push -u origin HEAD
```
