import argparse
import sys
import warnings
from getpass import GetPassWarning, getpass

from sqlalchemy.orm import Session

from pulse_api.auth.service import bootstrap_admin
from pulse_api.database import create_database_engine
from pulse_api.settings import Settings


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create the first Pulse administrator."
    )
    parser.add_argument("username")
    args = parser.parse_args()
    if not sys.stdin.isatty():
        parser.exit(1, "An interactive terminal is required.\n")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            password = getpass("Password: ")
            confirmation = getpass("Repeat password: ")
        if password != confirmation:
            raise ValueError("Passwords do not match.")
        engine = create_database_engine(Settings())
        try:
            with Session(engine) as db:
                bootstrap_admin(db, args.username, password)
        finally:
            engine.dispose()
    except (ValueError, GetPassWarning, EOFError, KeyboardInterrupt) as exc:
        parser.exit(1, f"{exc or 'Administrator creation canceled.'}\n")
    print("Administrator created.")


if __name__ == "__main__":
    main()
