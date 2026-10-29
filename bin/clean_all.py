#!/usr/bin/env python3
"""
Dual AI Session Cleaner (OpenAI Codex + Antigravity AGY)
File: bin/clean_all.py

Purges conversation session histories from:
1. OpenAI Codex CLI (/root/.codex)
2. Antigravity CLI (/root/.gemini/antigravity-cli), without preserving any sessions by default

SAFETY GUARANTEE:
Zero files inside the project repository (/sdcard/ReadEra/Backups/Jericho) are deleted.
"""

import os
import sys
import glob
import shutil
import argparse
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))

# AGY Paths
AGY_APP_DATA = "/root/.gemini/antigravity-cli"
AGY_BRAIN_DIR = os.path.join(AGY_APP_DATA, "brain")
AGY_CONVERSATIONS_DIR = os.path.join(AGY_APP_DATA, "conversations")
AGY_SUMMARIES_DB = os.path.join(AGY_APP_DATA, "conversation_summaries.db")
AGY_SUMMARIES_PB = os.path.join(AGY_APP_DATA, "jetbox_summaries_proto.pb")

# OpenAI Codex Paths
CODEX_DIR = "/root/.codex"
CODEX_SESSIONS_DIR = os.path.join(CODEX_DIR, "sessions")
CODEX_INDEX_FILE = os.path.join(CODEX_DIR, "session_index.jsonl")
CODEX_THREAD_DB = os.path.join(CODEX_DIR, "thread_history_1.sqlite")
CODEX_LOGS_DB = os.path.join(CODEX_DIR, "logs_2.sqlite")
CODEX_TMP_DIR = os.path.join(CODEX_DIR, "tmp")
CODEX_SNAPSHOTS_DIR = os.path.join(CODEX_DIR, "shell_snapshots")


def assert_outside_project(target_path):
    """
    Hard safety constraint:
    Raises an error if target_path is inside or equal to PROJECT_DIR.
    """
    real_target = os.path.realpath(target_path)
    real_project = os.path.realpath(PROJECT_DIR)
    if real_target == real_project or real_target.startswith(real_project + os.sep):
        raise RuntimeError(
            f"SAFETY ABORT: Target path is inside project directory! Refusing to delete: {target_path}"
        )


def get_path_size(path):
    """
    Returns total size of a file or directory tree in bytes.
    """
    if not os.path.exists(path):
        return 0
    if os.path.islink(path) or os.path.isfile(path):
        try:
            return os.path.getsize(path)
        except Exception:
            return 0
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            fp = os.path.join(root, f)
            try:
                total += os.path.getsize(fp)
            except Exception:
                pass
    return total


def format_size(bytes_val):
    """
    Formats bytes into human-readable string (KB or MB).
    """
    if bytes_val >= 1024 * 1024:
        return f"{bytes_val / (1024 * 1024):.1f} MB"
    elif bytes_val >= 1024:
        return f"{bytes_val / 1024:.1f} KB"
    else:
        return f"{bytes_val} bytes"


# ==============================================================================
# 1. Antigravity (AGY) Cleanup
# ==============================================================================

def detect_active_agy_session():
    """
    Dynamically detects the current active AGY session.
    """
    wal_files = glob.glob(os.path.join(AGY_CONVERSATIONS_DIR, "*.db-wal"))
    if wal_files:
        wal_files.sort(key=lambda f: os.path.getmtime(f), reverse=True)
        return os.path.basename(wal_files[0]).replace(".db-wal", "")

    db_files = glob.glob(os.path.join(AGY_CONVERSATIONS_DIR, "*.db"))
    if db_files:
        db_files.sort(key=lambda f: os.path.getmtime(f), reverse=True)
        return os.path.basename(db_files[0]).replace(".db", "")

    if os.path.isdir(AGY_BRAIN_DIR):
        dirs = [
            os.path.join(AGY_BRAIN_DIR, d)
            for d in os.listdir(AGY_BRAIN_DIR)
            if os.path.isdir(os.path.join(AGY_BRAIN_DIR, d))
        ]
        if dirs:
            dirs.sort(key=lambda d: os.path.getmtime(d), reverse=True)
            return os.path.basename(dirs[0])

    return None


def purge_agy_sessions(active_id=None, dry_run=False):
    """
    Purges AGY sessions from /root/.gemini/antigravity-cli.
    If active_id is None, purges ALL sessions (preserves none).
    If active_id is provided, preserves that session.
    Returns total bytes freed (or that would be freed).
    """
    if active_id:
        print(f"\n[AGY Cleanup] Active Session to keep: {active_id}")
    else:
        print("\n[AGY Cleanup] Purging ALL AGY sessions (no sessions preserved)...")

    purged_brains = 0
    purged_dbs = 0
    bytes_freed = 0

    if os.path.isdir(AGY_BRAIN_DIR):
        for entry in os.listdir(AGY_BRAIN_DIR):
            target_path = os.path.join(AGY_BRAIN_DIR, entry)
            if os.path.isdir(target_path):
                if active_id and entry == active_id:
                    continue
                assert_outside_project(target_path)
                size = get_path_size(target_path)
                bytes_freed += size
                if dry_run:
                    print(f"  [Dry-Run] Would purge AGY brain: {entry} ({format_size(size)})")
                else:
                    try:
                        shutil.rmtree(target_path)
                        purged_brains += 1
                        print(f"  Purged AGY brain: {entry} (freed {format_size(size)})")
                    except Exception as err:
                        bytes_freed -= size
                        print(f"  [Error] Failed to remove {target_path}: {err}")

    if os.path.isdir(AGY_CONVERSATIONS_DIR):
        for entry in os.listdir(AGY_CONVERSATIONS_DIR):
            if active_id and entry.startswith(active_id):
                continue
            target_path = os.path.join(AGY_CONVERSATIONS_DIR, entry)
            if os.path.isfile(target_path):
                assert_outside_project(target_path)
                size = get_path_size(target_path)
                bytes_freed += size
                if dry_run:
                    print(f"  [Dry-Run] Would purge AGY conversation: {entry} ({format_size(size)})")
                else:
                    try:
                        os.remove(target_path)
                        purged_dbs += 1
                        print(f"  Purged AGY conversation: {entry} (freed {format_size(size)})")
                    except Exception as err:
                        bytes_freed -= size
                        print(f"  [Error] Failed to remove {target_path}: {err}")

    # Reset conversation_summaries.db
    if os.path.isfile(AGY_SUMMARIES_DB):
        assert_outside_project(AGY_SUMMARIES_DB)
        initial_db_size = (
            get_path_size(AGY_SUMMARIES_DB)
            + get_path_size(AGY_SUMMARIES_DB + "-wal")
            + get_path_size(AGY_SUMMARIES_DB + "-shm")
        )
        if dry_run:
            if active_id:
                print(f"  [Dry-Run] Would remove inactive summaries from {AGY_SUMMARIES_DB} (keeping {active_id})")
            else:
                print(f"  [Dry-Run] Would truncate all summaries from {AGY_SUMMARIES_DB} (~{format_size(initial_db_size)})")
        else:
            try:
                con = sqlite3.connect(AGY_SUMMARIES_DB)
                cur = con.cursor()
                if active_id:
                    cur.execute("DELETE FROM conversation_summaries WHERE conversation_id != ?;", (active_id,))
                else:
                    cur.execute("DELETE FROM conversation_summaries;")
                con.commit()
                cur.execute("VACUUM;")
                con.close()

                for ext in ["-wal", "-shm"]:
                    f = AGY_SUMMARIES_DB + ext
                    if os.path.isfile(f):
                        try:
                            os.remove(f)
                        except Exception:
                            pass
                new_db_size = get_path_size(AGY_SUMMARIES_DB)
                db_freed = max(0, initial_db_size - new_db_size)
                bytes_freed += db_freed
                print(f"  Cleaned {AGY_SUMMARIES_DB} (freed ~{format_size(db_freed)}, new size: {format_size(new_db_size)}).")
            except Exception as err:
                print(f"  [Error] Failed to clean {AGY_SUMMARIES_DB}: {err}")

    # Remove jetbox_summaries_proto.pb if purging all
    if not active_id and os.path.isfile(AGY_SUMMARIES_PB):
        assert_outside_project(AGY_SUMMARIES_PB)
        pb_size = get_path_size(AGY_SUMMARIES_PB)
        bytes_freed += pb_size
        if dry_run:
            print(f"  [Dry-Run] Would remove {AGY_SUMMARIES_PB} ({format_size(pb_size)})")
        else:
            try:
                os.remove(AGY_SUMMARIES_PB)
                print(f"  Removed {AGY_SUMMARIES_PB} (freed {format_size(pb_size)}).")
            except Exception as err:
                bytes_freed -= pb_size
                print(f"  [Error] Failed to remove {AGY_SUMMARIES_PB}: {err}")

    action_label = "Would free" if dry_run else "Freed"
    if active_id:
        print(f"[AGY Cleanup] Processed inactive brain sessions and conversation files (kept: {active_id}). Total space {action_label.lower()}: {format_size(bytes_freed)}.")
    else:
        print(f"[AGY Cleanup] Processed brain sessions and conversation files (no sessions kept). Total space {action_label.lower()}: {format_size(bytes_freed)}.")

    return bytes_freed


# ==============================================================================
# 2. OpenAI Codex Cleanup
# ==============================================================================

def purge_codex_sessions(dry_run=False):
    """
    Purges all OpenAI Codex sessions, logs, and vacuum databases in /root/.codex.
    Returns total bytes freed (or that would be freed).
    """
    print("\n[OpenAI Codex Cleanup] Purging Codex sessions & history in /root/.codex...")
    if not os.path.isdir(CODEX_DIR):
        print("  [Notice] /root/.codex directory not found. Skipping Codex cleanup.")
        return 0

    bytes_freed = 0

    # A. Delete session files
    if os.path.isdir(CODEX_SESSIONS_DIR):
        assert_outside_project(CODEX_SESSIONS_DIR)
        session_files = glob.glob(os.path.join(CODEX_SESSIONS_DIR, "**", "*.jsonl"), recursive=True)
        print(f"  Found {len(session_files)} Codex session file(s).")
        for sf in session_files:
            sf_size = get_path_size(sf)
            bytes_freed += sf_size
            if dry_run:
                print(f"  [Dry-Run] Would remove session: {sf} ({format_size(sf_size)})")
            else:
                try:
                    os.remove(sf)
                except Exception as err:
                    bytes_freed -= sf_size
                    print(f"  [Error] Failed to remove {sf}: {err}")

    # B. Reset session_index.jsonl
    if os.path.isfile(CODEX_INDEX_FILE):
        assert_outside_project(CODEX_INDEX_FILE)
        idx_size = get_path_size(CODEX_INDEX_FILE)
        bytes_freed += idx_size
        if dry_run:
            print(f"  [Dry-Run] Would truncate session_index.jsonl ({format_size(idx_size)})")
        else:
            try:
                open(CODEX_INDEX_FILE, "w").close()
                print(f"  Reset session_index.jsonl to 0 bytes (freed {format_size(idx_size)}).")
            except Exception as err:
                bytes_freed -= idx_size
                print(f"  [Error] Failed to reset {CODEX_INDEX_FILE}: {err}")

    # C. Truncate & vacuum thread_history_1.sqlite
    if os.path.isfile(CODEX_THREAD_DB):
        assert_outside_project(CODEX_THREAD_DB)
        initial_th_size = (
            get_path_size(CODEX_THREAD_DB)
            + get_path_size(CODEX_THREAD_DB + "-wal")
            + get_path_size(CODEX_THREAD_DB + "-shm")
        )
        print(f"  Codex thread history size: {format_size(initial_th_size)}")
        if dry_run:
            print("  [Dry-Run] Would truncate and VACUUM thread_history_1.sqlite")
        else:
            try:
                con = sqlite3.connect(CODEX_THREAD_DB)
                cur = con.cursor()
                for table in [
                    "thread_turns",
                    "thread_items",
                    "thread_history_projection_state",
                    "thread_realtime_items",
                ]:
                    try:
                        cur.execute(f"DELETE FROM {table};")
                    except Exception:
                        pass
                con.commit()
                cur.execute("VACUUM;")
                con.close()

                # Clean WAL and SHM
                for ext in ["-wal", "-shm"]:
                    f = CODEX_THREAD_DB + ext
                    if os.path.isfile(f):
                        try:
                            os.remove(f)
                        except Exception:
                            pass

                new_size = get_path_size(CODEX_THREAD_DB)
                th_freed = max(0, initial_th_size - new_size)
                bytes_freed += th_freed
                print(f"  Cleaned thread_history_1.sqlite (freed ~{format_size(th_freed)}, new size: {format_size(new_size)}).")
            except Exception as err:
                print(f"  [Error] Failed to vacuum {CODEX_THREAD_DB}: {err}")

    # D. Truncate & vacuum logs_2.sqlite
    if os.path.isfile(CODEX_LOGS_DB):
        assert_outside_project(CODEX_LOGS_DB)
        initial_log_size = (
            get_path_size(CODEX_LOGS_DB)
            + get_path_size(CODEX_LOGS_DB + "-wal")
            + get_path_size(CODEX_LOGS_DB + "-shm")
        )
        if dry_run:
            print(f"  [Dry-Run] Would truncate logs_2.sqlite ({format_size(initial_log_size)})")
        else:
            try:
                con = sqlite3.connect(CODEX_LOGS_DB)
                cur = con.cursor()
                try:
                    cur.execute("DELETE FROM logs;")
                    con.commit()
                    cur.execute("VACUUM;")
                except Exception:
                    pass
                con.close()

                for ext in ["-wal", "-shm"]:
                    f = CODEX_LOGS_DB + ext
                    if os.path.isfile(f):
                        try:
                            os.remove(f)
                        except Exception:
                            pass

                new_log_size = get_path_size(CODEX_LOGS_DB)
                log_freed = max(0, initial_log_size - new_log_size)
                bytes_freed += log_freed
                print(f"  Cleaned logs_2.sqlite (freed ~{format_size(log_freed)}, new size: {format_size(new_log_size)}).")
            except Exception as err:
                print(f"  [Error] Failed to vacuum {CODEX_LOGS_DB}: {err}")

    # E. Clean tmp & snapshots
    for d in [CODEX_TMP_DIR, CODEX_SNAPSHOTS_DIR]:
        if os.path.isdir(d):
            assert_outside_project(d)
            for f in glob.glob(os.path.join(d, "*")):
                f_size = get_path_size(f)
                bytes_freed += f_size
                if dry_run:
                    print(f"  [Dry-Run] Would remove temp file: {f} ({format_size(f_size)})")
                else:
                    try:
                        if os.path.isdir(f):
                            shutil.rmtree(f)
                        else:
                            os.remove(f)
                    except Exception:
                        bytes_freed -= f_size

    action_label = "Would free" if dry_run else "Freed"
    print(f"[OpenAI Codex Cleanup] Purge complete. Total space {action_label.lower()}: {format_size(bytes_freed)}.")
    return bytes_freed


def main():
    parser = argparse.ArgumentParser(
        description="Dual AI Session Cleaner (OpenAI Codex + Antigravity AGY)"
    )
    parser.add_argument(
        "--keep-agy",
        type=str,
        default=None,
        help="Specify active AGY session ID to keep (default: none, purges all sessions)",
    )
    parser.add_argument(
        "--keep-active",
        action="store_true",
        help="Auto-detect and preserve the active AGY session (default: False, purges all sessions)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate cleanup without deleting any files",
    )
    parser.add_argument(
        "--skip-codex",
        action="store_true",
        help="Skip cleaning OpenAI Codex sessions",
    )
    parser.add_argument(
        "--skip-agy",
        action="store_true",
        help="Skip cleaning AGY sessions",
    )

    args = parser.parse_args()

    print("=== Dual AI Session Cleanup Utility (OpenAI Codex + AGY) ===")
    print(f"Safety Rule: Strictly zero deletions inside project directory: {PROJECT_DIR}")

    total_freed = 0

    # 1. Clean OpenAI Codex
    if not args.skip_codex:
        total_freed += purge_codex_sessions(dry_run=args.dry_run)

    # 2. Clean AGY
    if not args.skip_agy:
        active_id = None
        if args.keep_agy:
            active_id = args.keep_agy
        elif args.keep_active:
            active_id = detect_active_agy_session()
            if not active_id:
                print("\n[Warning] Could not detect active AGY session to keep. Proceeding without preserving any session.")

        total_freed += purge_agy_sessions(active_id=active_id, dry_run=args.dry_run)

    action_label = "Would free" if args.dry_run else "Freed"
    print(f"\n=== Cleanup Completed Successfully: {action_label} {format_size(total_freed)} in total (Project directory untouched) ===")


if __name__ == "__main__":
    main()
