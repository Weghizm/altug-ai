"""Create the first administrator locally without storing a plaintext password."""
import argparse
import getpass

import db
from admin_store import register_account
from auth import hash_password


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", required=True)
    args = parser.parse_args()
    username = args.username.strip()
    if not 3 <= len(username) <= 64:
        parser.error("Username must contain 3 to 64 characters.")
    password = getpass.getpass("Password: ")
    if not 6 <= len(password) <= 128:
        parser.error("Password must contain 6 to 128 characters.")
    if password != getpass.getpass("Confirm password: "):
        parser.error("Passwords do not match.")
    try:
        user = register_account(username, hash_password(password), bootstrap=True)
    except ValueError as exc:
        parser.error(str(exc))
    print("Administrator created:", user["username"])
