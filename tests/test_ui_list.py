"""TC-PROG-02,03; TC-LIST-19; TC-SORT-02,06."""
import sys
import pytest
from PySide6.QtWidgets import QMessageBox
from pytestqt import qtbot

from PlannerApp.services.settings_manager import SettingsManager


@pytest.fixture
def window(tmp_path, monkeypatch, qtbot):
    db_path = str(tmp_path / "planner.db")

    # Патчим метод у того же класса, который импортирует main.py
    from PlannerApp.services.settings_manager import SettingsManager
    monkeypatch.setattr(SettingsManager, "get_db_path", lambda self: db_path)

    # На всякий случай — по строковому пути, если тестировщик импортирует иначе
    monkeypatch.setattr(
        "services.settings_manager.SettingsManager.get_db_path",
        lambda self: db_path,
    )

    # Принудительно сбрасываем модуль main, чтобы не тянуть кэш
    import sys
    sys.modules.pop("main", None)

    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.No)
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: QMessageBox.Ok)
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: QMessageBox.Ok)
    monkeypatch.setattr(sys, "exit", lambda code=0: None)

    from PlannerApp.main import MainWindow
    w = MainWindow()
    qtbot.addWidget(w)
    yield w
    try:
        w.close()
    except Exception:
        pass


class TestMainWindowAutomated:
    def test_progress_empty(self, window):                  # TC-PROG-02
        assert window.progress_label.text() == "Выполнено: 0 из 0"

    def test_empty_label_visible(self, window):  # TC-PROG-03
        assert not window.empty_label.isHidden()
        assert window.empty_label.text() == "Пока ничего нет"

    def test_clear_disabled_empty(self, window):            # TC-LIST-19
        assert not window.clear_action.isEnabled()

    def test_sort_options_include_default(self, window):    # TC-SORT-02 -> DEF-16
        items = [window.sort_combo.itemText(i) for i in range(window.sort_combo.count())]
        assert items == [
            "По дате (старые)", "По дате (новые)",
            "По важности (убывание)", "По важности (возрастание)",
        ]

    def test_filter_default_all(self, window):              # TC-SORT-06
        assert window.filter_combo.currentText() == "все"
