import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PySide6.QtCore import QSettings


@pytest.fixture(autouse=True)
def private_preferences(tmp_path_factory, monkeypatch):
    """Tests never read or change the preferences of the installed application."""
    import fxjpeg.app as app_module
    path = str(tmp_path_factory.mktemp('prefs') / 'settings.ini')

    def store():
        return QSettings(path, QSettings.Format.IniFormat)

    store().setValue('language', 'ro')
    monkeypatch.setattr(app_module, 'settings_store', store)
    return store
