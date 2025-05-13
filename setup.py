"""py2app build script for BandwidthBuddy.

Build a standalone macOS .app bundle with:

    pip install py2app
    python setup.py py2app

The result lands in ``dist/BandwidthBuddy.app``.
"""

from setuptools import setup

APP = ["run_app.py"]
DATA_FILES = []
OPTIONS = {
    "argv_emulation": True,
    "iconfile": None,
    "packages": ["rumps"],
    "includes": ["rumps"],
    "plist": {
        "CFBundleName": "BandwidthBuddy",
        "CFBundleDisplayName": "BandwidthBuddy",
        "CFBundleIdentifier": "pk.techrealm.bandwidthbuddy",
        "CFBundleVersion": "1.0.0",
        "LSUIElement": True,  # menu-bar app: no dock icon
    },
}

setup(
    name="BandwidthBuddy",
    version="1.0.0",
    app=APP,
    data_files=DATA_FILES,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
