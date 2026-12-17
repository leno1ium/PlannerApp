import pytest
from datetime import date, timedelta
from domain.task import Task, Priority


def test_task_valid_creation():
    """Тест: Корректная задача создается без ошибок"""
    today = date(2026, 11, 16)
    task = Task(name="Купить молоко", save_date=today)
    assert task.is_valid() is True
    assert len(task.errors) == 0


def test_task_empty_name():
    """Тест: Название не может быть пустым или из пробелов"""
    today = date(2026, 11, 16)
    task1 = Task(name="", save_date=today)
    task2 = Task(name="   ", save_date=today)
    assert task1.is_valid() is False
    assert "Название не может быть пустым" in task1.errors
    assert task2.is_valid() is False


def test_task_name_trimming():
    """Тест: Пробелы по краям обрезаются, внутренние сохраняются"""
    today = date(2026, 11, 16)
    task = Task(name="  Сделать  отчет  ", save_date=today)
    assert task.name == "Сделать  отчет"


def test_task_name_max_length():
    """Тест: Название не может быть длиннее 255 символов"""
    today = date(2026, 11, 16)
    task = Task(name="A" * 256, save_date=today)
    assert task.is_valid() is False
    assert "Название ограничено 255 символами" in task.errors


def test_task_past_date_forbidden():
    """Тест: Дата не может быть в прошлом относительно даты сохранения"""
    save_date = date(2026, 11, 16)
    past_date = date(2026, 11, 15)  # Вчера
    task = Task(name="Просроченная", target_date=past_date, save_date=save_date)
    assert task.is_valid() is False
    assert "Дата не может быть в прошлом" in task.errors


def test_task_days_logic():
    """Тест: Если указаны дни, дата рассчитывается от даты сохранения"""
    save_date = date(2026, 11, 16)
    task = Task(name="Через 5 дней", days=5, save_date=save_date)
    assert task.calculated_date == date(2026, 11, 21)


def test_task_days_zero():
    """Тест: 0 дней - это сегодняшняя дата"""
    save_date = date(2026, 11, 16)
    task = Task(name="Сегодня", days=0, save_date=save_date)
    assert task.calculated_date == save_date
    assert task.is_valid() is True


def test_task_days_max_limit():
    """Тест: Максимум 36500 дней"""
    save_date = date(2026, 11, 16)
    task_valid = Task(name="Максимум", days=36500, save_date=save_date)
    task_invalid = Task(name="Перебор", days=36501, save_date=save_date)

    assert task_valid.is_valid() is True
    assert task_invalid.is_valid() is False
    assert "Количество дней не может превышать 36500" in task_invalid.errors


def test_task_negative_days():
    """Тест: Отрицательное количество дней запрещено"""
    save_date = date(2026, 11, 16)
    task = Task(name="Минус", days=-1, save_date=save_date)
    assert task.is_valid() is False
    assert "Количество дней не может быть отрицательным" in task.errors


def test_task_date_and_days_conflict():
    """Тест: Нельзя одновременно указать дату и дни (логика 'одно из двух')"""
    save_date = date(2026, 11, 16)
    task = Task(name="Конфликт", target_date=date(2026, 11, 20), days=5, save_date=save_date)
    assert task.is_valid() is False
    assert "Укажите либо дату, либо количество дней" in task.errors