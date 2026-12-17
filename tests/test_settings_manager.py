"""TC-ENV-03, 04."""
import os
import sys
import pytest
from pathlib import Path
from services.settings_manager import SettingsManager

if sys.platform == "win32":
    import winreg
else:
    winreg = None


@pytest.fixture(autouse=True)
def clean_reg():
    if winreg is None:
        yield
        return
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, r"Software\Planner")
    except FileNotFoundError:
        pass
    yield
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, r"Software\Planner")
    except FileNotFoundError:
        pass


@pytest.mark.skipif(winreg is None, reason="Windows only")
class TestSettings:
    def test_default_path(self):                            # TC-ENV-03
        s = SettingsManager()
        expected = str(Path(os.getenv("APPDATA")) / "Planner" / "planner.db")
        assert s.get_db_path() == expected

    def test_set_and_get_path(self, tmp_path):              # TC-ENV-04
        s = SettingsManager()
        custom = str(tmp_path / "custom" / "planner.db")
        s.set_db_path(custom)
        assert s.get_db_path() == custom
