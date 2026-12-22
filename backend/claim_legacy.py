"""Explicit, offline ownership transfer for pre-authentication records."""
import argparse
import json

import db

TABLES = ("documents", "quizzes", "quiz_results", "chat_messages", "case_evaluations", "kp_attempts")


def claim_legacy(username: str, apply: bool = False, include_settings: bool = False):
    conn = db.get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        user = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if not user:
            raise ValueError("Target user does not exist.")
        counts = {
            table: conn.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id IS NULL").fetchone()[0]
            for table in TABLES
        }
        settings_count = conn.execute("SELECT COUNT(*) FROM settings").fetchone()[0] if include_settings else 0
        if apply:
            for table in TABLES:
                conn.execute(f"UPDATE {table} SET user_id = ? WHERE user_id IS NULL", (user["id"],))
            if include_settings:
                conn.execute(
                    "INSERT OR IGNORE INTO user_settings (user_id, key, value) "
                    "SELECT ?, key, value FROM settings", (user["id"],)
                )
            conn.commit()
        else:
            conn.rollback()
        return {"records": counts, "legacy_settings": settings_count, "applied": apply}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--include-settings", action="store_true")
    args = parser.parse_args()
    try:
        print(json.dumps(claim_legacy(args.username, args.apply, args.include_settings), indent=2))
    except ValueError as exc:
        parser.error(str(exc))
