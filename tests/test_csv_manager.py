"""TC-CSV-01,02,03,04,12,13,14,15,16..24,25..27,32..35."""
import csv
from datetime import date
from domain.task import Task, Priority
from services.csv_manager import CSVManager


class TestExport:
    def test_export_format(self, tmp_path):                 # TC-CSV-01..04
        f = tmp_path / "out.csv"
        t = Task(name="Test", target_date=date(2026, 12, 31), priority=Priority.HIGH)
        CSVManager.export_to_csv(str(f), [t])
        raw = f.read_bytes()
        assert raw.startswith(b"\xef\xbb\xbf")              # BOM
        text = raw.decode("utf-8-sig")
        lines = text.splitlines()
        assert lines[0] == "Название;Дата;Важность;Статус"
        assert lines[1] == "Test;2026-12-31;важная;В работе"

    def test_export_empty_date(self, tmp_path):             # TC-CSV-15
        f = tmp_path / "out.csv"
        CSVManager.export_to_csv(str(f), [Task(name="NoDate")])
        text = f.read_text("utf-8-sig")
        assert "NoDate;;обычная;В работе" in text

    def test_export_completed_status(self, tmp_path):       # TC-CSV-13
        f = tmp_path / "out.csv"
        CSVManager.export_to_csv(str(f), [Task(name="Done", is_completed=True)])
        assert "Выполнена" in f.read_text("utf-8-sig")


class TestImport:
    def _w(self, tmp_path, content):
        f = tmp_path / "in.csv"
        f.write_text(content, encoding="utf-8-sig")
        return str(f)

    def test_empty_name_skipped(self, tmp_path):            # TC-CSV-16
        f = self._w(tmp_path, "Название;Дата;Важность;Статус\n;2026-12-31;обычная;В работе\n")
        tasks, errors = CSVManager.import_from_csv(f, date(2026, 1, 1))
        assert tasks == []
        assert "пустое название" in errors[0]

    def test_long_name_skipped(self, tmp_path):             # TC-CSV-17
        f = self._w(tmp_path, f"Название;Дата;Важность;Статус\n{'A'*256};;обычная;В работе\n")
        tasks, errors = CSVManager.import_from_csv(f, date(2026, 1, 1))
        assert tasks == []
        assert "длиннее 255" in errors[0]

    def test_bad_date_skipped(self, tmp_path):              # TC-CSV-18
        f = self._w(tmp_path, "Название;Дата;Важность;Статус\nTest;31.12.2026;обычная;В работе\n")
        tasks, errors = CSVManager.import_from_csv(f, date(2026, 1, 1))
        assert tasks == []
        assert "неверный формат даты" in errors[0]

    def test_past_date_skipped(self, tmp_path):             # TC-CSV-19
        f = self._w(tmp_path, "Название;Дата;Важность;Статус\nTest;2020-01-01;обычная;В работе\n")
        tasks, errors = CSVManager.import_from_csv(f, date(2026, 1, 1))
        assert tasks == []
        assert "дата в прошлом" in errors[0]

    def test_completed_with_past_date_skipped(self, tmp_path):  # TC-CSV-20
        f = self._w(tmp_path, "Название;Дата;Важность;Статус\nTest;2020-01-01;обычная;Выполнена\n")
        tasks, errors = CSVManager.import_from_csv(f, date(2026, 1, 1))
        assert tasks == []
        assert "дата в прошлом" in errors[0]

    def test_unknown_priority_skipped(self, tmp_path):      # TC-CSV-21
        f = self._w(tmp_path, "Название;Дата;Важность;Статус\nTest;;срочная;В работе\n")
        tasks, errors = CSVManager.import_from_csv(f, date(2026, 1, 1))
        assert tasks == []
        assert "неизвестная важность" in errors[0]

    def test_unknown_status_skipped(self, tmp_path):        # TC-CSV-22
        f = self._w(tmp_path, "Название;Дата;Важность;Статус\nTest;;обычная;Отменена\n")
        tasks, errors = CSVManager.import_from_csv(f, date(2026, 1, 1))
        assert tasks == []
        assert "неизвестный статус" in errors[0]

    def test_short_row_silently_skipped(self, tmp_path):    # TC-CSV-23 -> DEF-12 (ожидается FAIL)
        f = self._w(tmp_path, "Название;Дата;Важность;Статус\nTest;2026-12-31\n")
        tasks, errors = CSVManager.import_from_csv(f, date(2026, 1, 1))
        assert tasks == []
        assert errors == []

    def test_message_dash_format(self, tmp_path):           # TC-CSV-26 -> DEF-13 (ожидается FAIL)
        f = self._w(tmp_path, "Название;Дата;Важность;Статус\n;2026-12-31;обычная;В работе\n")
        _, errors = CSVManager.import_from_csv(f, date(2026, 1, 1))
        assert "\u2014" in errors[0]

    def test_valid_row_loaded(self, tmp_path):              # TC-CSV-32
        f = self._w(tmp_path, "Название;Дата;Важность;Статус\nTest;2026-12-31;важная;Выполнена\n")
        tasks, errors = CSVManager.import_from_csv(f, date(2026, 1, 1))
        assert len(tasks) == 1 and tasks[0].is_completed
        assert tasks[0].priority == Priority.HIGH
        assert errors == []

    def test_multiple_same_names(self, tmp_path):           # TC-CSV-33, 34
        f = self._w(tmp_path, "Название;Дата;Важность;Статус\nTest;;обычная;В работе\nTest;;обычная;В работе\n")
        tasks, _ = CSVManager.import_from_csv(f, date(2026, 1, 1))
        assert len(tasks) == 2
