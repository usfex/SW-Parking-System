# PyInstaller recipe for the Windows application. Run build.bat to use it.
from pathlib import Path

ROOT = Path(SPECPATH).parent
ASSETS = ROOT / "campus_parking" / "views" / "assets"

analysis = Analysis(
    [str(ROOT / "campus_parking" / "__main__.py")],
    pathex=[str(ROOT)],
    datas=[(str(ASSETS), "campus_parking/views/assets")],
    excludes=["tkinter", "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick"],
)

# Qt parts the application never uses. Leaving them out makes the file much smaller.
UNUSED = ("opengl32sw", "Qt6Pdf", "Qt6Quick", "Qt6Qml", "Qt6Network", "Qt6VirtualKeyboard")
analysis.binaries = [b for b in analysis.binaries if not any(name in b[0] for name in UNUSED)]
analysis.datas = [d for d in analysis.datas if "translations" not in d[0]]

exe = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="SmartCampusParking",
    icon=str(ASSETS / "app.ico"),
    console=False,
    upx=False,
)

# A folder, not a single file. A single file unpacks itself on every start, which takes seconds.
COLLECT(exe, analysis.binaries, analysis.datas, name="SmartCampusParking", upx=False)
