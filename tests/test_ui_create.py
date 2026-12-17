"""TC-CREATE-01,04,05,06,07,09,14,16,19,20,21,23,28,29."""
import pytest
from PySide6.QtWidgets import QDialogButtonBox, QMessageBox
from PySide6.QtCore import QDate
from PlannerApp.main import TaskDialog


@pytest.fixture
def dialog(qtbot):
    d = TaskDialog()
    qtbot.addWidget(d)
    return d


class TestTaskDialogAutomated:
    def test_opens_modal(self, dialog):                     # TC-CREATE-01
        assert dialog.isModal()

    def test_priority_default_normal(self, dialog):         # TC-CREATE-04
        assert dialog.priority_input.currentText() == "обычная"

    def test_priority_options(self, dialog):                # TC-CREATE-05
        items = [dialog.priority_input.itemText(i) for i in range(dialog.priority_input.count())]
        assert items == ["малозначительная", "обычная", "важная"]

    def test_date_clears_days(self, dialog):                # TC-CREATE-06
        dialog.days_input.setValue(5)
        dialog.date_input.setDate(QDate.currentDate().addDays(3))
        assert dialog.days_input.value() == -1

    def test_days_clears_date(self, dialog):                # TC-CREATE-07
        dialog.date_input.setDate(QDate.currentDate().addDays(3))
        dialog.days_input.setValue(5)
        assert dialog.date_input.date() == dialog.date_input.minimumDate()

    def test_save_disabled_empty_name(self, dialog):        # TC-CREATE-19
        assert not dialog.button_box.button(QDialogButtonBox.StandardButton.Save).isEnabled()

    def test_save_disabled_whitespace_name(self, dialog):   # TC-CREATE-20
        dialog.name_input.setText("   ")
        assert not dialog.button_box.button(QDialogButtonBox.StandardButton.Save).isEnabled()

    def test_save_enabled_with_name(self, dialog):          # TC-CREATE-21
        dialog.name_input.setText("Test")
        assert dialog.button_box.button(QDialogButtonBox.StandardButton.Save).isEnabled()

    def test_name_max_length_blocks_256(self, dialog):      # TC-CREATE-23
        dialog.name_input.setText("A" * 255)
        dialog.name_input.insert("B")
        assert len(dialog.name_input.text()) == 255

    def test_esc_empty_closes_no_confirm(self, dialog, monkeypatch):  # TC-CREATE-28
        calls = []

        def fake_question(parent, title, text, buttons, *a, **k):
            calls.append((title, text, buttons))
            return QMessageBox.Cancel

        monkeypatch.setattr(QMessageBox, "question", fake_question)
        dialog.name_input.setText("x")
        dialog.reject()
        assert len(calls) == 1
        _, text, buttons = calls[0]
        assert "Закрыть форму без сохранения" in text
        # ТЗ: кнопки «Закрыть» и «Отмена»; по факту Yes|No — FAIL
        assert buttons == (QMessageBox.Close | QMessageBox.Cancel)

    def test_esc_dirty_asks_confirm(self, dialog, monkeypatch):       # TC-CREATE-29 -> DEF-08
        calls = []
        monkeypatch.setattr(QMessageBox, "question",
                            lambda *a, **k: calls.append(a) or QMessageBox.No)
        dialog.name_input.setText("x")
        dialog.reject()
        assert len(calls) == 1

    def test_days_range_max(self, dialog):                  # TC-CREATE-15 -> DEF-06
        dialog.name_input.setText("Test")
        dialog.days_input.setValue(36501)
        # ТЗ: ошибка сразу при вводе, красная подсветка, сохранение заблокировано
        assert dialog.days_input.value() == 36501  # FAIL: виджет не принимает
        assert dialog.button_box.button(
            QDialogButtonBox.StandardButton.Save
        ).isEnabled() is False

    def test_days_range_min(self, dialog):                  # TC-CREATE-16 -> DEF-06
        dialog.name_input.setText("Test")
        dialog.days_input.setValue(-5)
        assert dialog.days_input.value() == -5
