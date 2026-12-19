# PyInstaller recipe for SmartCampusParking.exe, which runs the website and opens it in Chrome.
from pathlib import Path

ROOT = Path(SPECPATH).parent
WEB = ROOT / "campus_parking" / "web"

analysis = Analysis(
    [str(WEB / "__main__.py")],
    pathex=[str(ROOT)],
    datas=[
        (str(WEB / "templates"), "campus_parking/web/templates"),
        (str(WEB / "static"), "campus_parking/web/static"),
    ],
    excludes=["PySide6", "shiboken6", "tkinter", "PIL", "pytest", "setuptools"],
)

exe = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="SmartCampusParking",
    icon=str(ROOT / "campus_parking" / "views" / "assets" / "app.ico"),
    console=True,  # The window tells the user that the website is running, and stops it when closed.
    upx=False,
)

# A folder, not a single file. A single file unpacks itself on every start, which is slower.
COLLECT(exe, analysis.binaries, analysis.datas, name="SmartCampusParking", upx=False)
