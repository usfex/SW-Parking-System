"""Start the website and open it in Chrome: python -m campus_parking.web"""

import argparse
import sys
from pathlib import Path

from waitress import create_server

from campus_parking import APP_NAME
from campus_parking.models import ParkingError
from campus_parking.settings import data_folder, default_database
from campus_parking.web.launcher import PortState, address, choose_port, open_website
from campus_parking.web.server import create_website, load_secret_key

DEFAULT_PORTS = range(8000, 8010)


def read_options() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} website")
    parser.add_argument("--database", type=Path, help="use this database file")
    parser.add_argument("--port", type=int, help="use this port instead of the first free one")
    parser.add_argument(
        "--network", action="store_true", help="let phones and computers on this network connect"
    )
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser")
    parser.add_argument("--no-demo", action="store_true", help="do not add sample data")
    return parser.parse_args()


def run(options: argparse.Namespace) -> str | None:
    """Serve the website until the window is closed. Returns a message if it cannot start."""
    choice = choose_port([options.port] if options.port else DEFAULT_PORTS)
    if choice is None:
        return "Another program is using the website's port. Close it, or choose one with --port."
    port, state = choice
    url = address(port)
    if state is PortState.OUR_WEBSITE:
        print(f"{APP_NAME} is already running at {url}")
        if not options.no_browser:
            open_website(url)
        return None

    site = create_website(
        options.database or default_database(),
        load_secret_key(data_folder() / "website.key"),
        demo=not options.no_demo,
    )
    host = "0.0.0.0" if options.network else "127.0.0.1"
    server = create_server(site, host=host, port=port, threads=8)
    print(f"\n  {APP_NAME} is running at {url}\n")
    print("  Keep this window open while you use the website. Close it to stop.", flush=True)
    if not options.no_browser:
        open_website(url)
    server.run()
    return None


def main() -> int:
    try:
        problem = run(read_options())
    except (ParkingError, OSError) as error:
        problem = str(error)
    if problem:
        print(f"The website could not start. {problem}", file=sys.stderr)
        if getattr(sys, "frozen", False) and sys.stdin and sys.stdin.isatty():
            input("Press Enter to close this window.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
