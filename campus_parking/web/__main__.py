"""Start the website: python -m campus_parking.web"""

import argparse
import threading
import webbrowser
from pathlib import Path

from waitress import serve

from campus_parking import APP_NAME
from campus_parking.settings import data_folder, default_database
from campus_parking.web.server import create_website, load_secret_key


def main() -> None:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} website")
    parser.add_argument("--database", type=Path, default=None, help="use this database file")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--network", action="store_true", help="let phones and computers on this network connect"
    )
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser")
    parser.add_argument("--no-demo", action="store_true", help="do not add sample data")
    options = parser.parse_args()

    site = create_website(
        options.database or default_database(),
        load_secret_key(data_folder() / "website.key"),
        demo=not options.no_demo,
    )
    address = f"http://127.0.0.1:{options.port}"
    print(f"{APP_NAME} is running at {address}\nPress Ctrl+C to stop.")
    if not options.no_browser:
        threading.Timer(0.7, webbrowser.open, [address]).start()
    serve(site, host="0.0.0.0" if options.network else "127.0.0.1", port=options.port, threads=8)


if __name__ == "__main__":
    main()
