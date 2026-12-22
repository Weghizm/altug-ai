"""Offline administrator promotion for an existing account."""
import argparse
import db
from admin_store import _audit


def promote(username, apply=False):
    conn = db.get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        user = conn.execute("SELECT id, username FROM users WHERE username = ?", (username,)).fetchone()
        if not user:
            raise ValueError("Account not found")
        if apply:
            conn.execute("UPDATE users SET role = 'admin', status = 'approved' WHERE id = ?", (user["id"],))
            _audit(conn, "offline-operator", "promote_admin", user["id"])
            conn.commit()
        else:
            conn.rollback()
        return user["username"]
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        print(("Promoted: " if args.apply else "Preview: ") + promote(args.username, args.apply))
    except ValueError as exc:
        parser.error(str(exc))
