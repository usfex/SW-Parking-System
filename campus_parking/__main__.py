"""Entry point: python -m campus_parking"""

import argparse
import logging
import os
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from campus_parking import APP_NAME, __version__
from campus_parking.application import Application
from campus_parking.demo_data import load_demo_data
from campus_parking.models import ParkingError
from campus_parking.views.main_window import MainWindow
from campus_parking.views.theme import apply_theme


def data_folder() -> Path:
    base = os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share"
    return Path(base) / "SmartCampusParking"


def report_crash(error_type, error, traceback) -> None:
    """Log an unexpected error and keep the window open instead of closing without a word."""
    logging.error("Unexpected error", exc_info=(error_type, error, traceback))
    QMessageBox.critical(
        None,
        APP_NAME,
        "Something went wrong, and the last action may not have finished.\n\n"
        f"Details were saved in {data_folder() / 'errors.log'}",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} {__version__}")
    parser.add_argument("--database", type=Path, help="use this database file")
    parser.add_argument("--no-demo", action="store_true", help="do not add sample data")
    options = parser.parse_args()

    folder = data_folder()
    folder.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=folder / "errors.log", level=logging.ERROR, encoding="utf-8")

    qt_app = QApplication(sys.argv[:1])
    qt_app.setApplicationName(APP_NAME)
    apply_theme(qt_app)
    sys.excepthook = report_crash
    try:
        app = Application(options.database or folder / "parking.db")
        if app.is_new and not options.no_demo:
            load_demo_data(app)
    except ParkingError as error:
        QMessageBox.critical(None, APP_NAME, str(error))
        return 1

    window = MainWindow(app)
    window.show()
    exit_code = qt_app.exec()
    app.close()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
