"""TC-CREATE-13,14,15,16,17,22,23,26; TC-CSV-17,18,19,20,21,22; TC-CREATE-11."""
import pytest
from datetime import date, timedelta
from domain.task import Task, Priority


class TestNameValidation:
    def test_empty_name_invalid(self):                      # TC-CREATE-19
        t = Task(name="")
        assert not t.is_valid()
        assert "Название не может быть пустым" in t.errors

    def test_whitespace_name_invalid(self):                 # TC-CREATE-20
        t = Task(name="   ")
        assert not t.is_valid()
        assert t.name == ""

    def test_name_1_char_valid(self):                       # TC-CREATE-22
        assert Task(name="A").is_valid()

    def test_name_255_valid(self):                          # TC-CREATE-23
        assert Task(name="A" * 255).is_valid()

    def test_name_256_invalid(self):                        # TC-CREATE-23
        t = Task(name="A" * 256)
        assert not t.is_valid()
        assert "Название ограничено 255 символами" in t.errors

    def test_internal_spaces_preserved(self):               # TC-CREATE-26
        t = Task(name="  a  b  ")
        assert t.name == "a  b"


class TestDateDaysRules:
    def test_both_date_and_days_invalid(self):              # TC-CREATE-10
        t = Task(name="x", target_date=date.today() + timedelta(1), days=1)
        assert not t.is_valid()

    def test_days_0_equals_today(self):                     # TC-CREATE-13
        save = date(2026, 1, 15)
        t = Task(name="x", days=0, save_date=save)
        assert t.calculated_date == save
        assert t.is_valid()

    def test_days_36500_valid(self):                        # TC-CREATE-14
        assert Task(name="x", days=36500).is_valid()

    def test_days_36501_invalid(self):                      # TC-CREATE-15
        t = Task(name="x", days=36501)
        assert not t.is_valid()
        assert "Количество дней не может превышать 36500" in t.errors

    def test_days_negative_invalid(self):                   # TC-CREATE-16
        t = Task(name="x", days=-1)
        assert not t.is_valid()
        assert "Количество дней не может быть отрицательным" in t.errors

    def test_past_target_date_invalid(self):                # TC-CREATE-17
        t = Task(name="x", target_date=date.today() - timedelta(1))
        assert not t.is_valid()
        assert "Дата не может быть в прошлом" in t.errors

    def test_save_date_used_for_calculation(self):          # TC-CREATE-11, 20
        save = date(2026, 1, 15)
        t = Task(name="x", days=1, save_date=save)
        assert t.calculated_date == date(2026, 1, 16)

    def test_priority_default_normal(self):                 # TC-CREATE-04
        assert Task(name="x").priority == Priority.NORMAL
