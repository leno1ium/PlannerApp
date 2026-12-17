import pytest
from unittest.mock import patch
from pathlib import Path
from datetime import date

from domain.task import Task, Priority
from services.csv_manager import CSVManager
from services.settings_manager import SettingsManager


def test_csv_export_format(tmp_path):
    """Тест: Экспорт создает файл с правильной кодировкой BOM и разделителем"""
    csv_file = tmp_path / "export.csv"
    tasks = [
        Task(name="Задача 1", target_date=date(2026, 12, 1), priority=Priority.HIGH, save_date=date(2026, 11, 1)),
        Task(name="Задача 2", is_completed=True, save_date=date(2026, 11, 1))
    ]
    
    CSVManager.export_to_csv(str(csv_file), tasks)
    
    assert csv_file.exists()
    # Проверяем BOM (utf-8-sig)
    with open(csv_file, "r", encoding="utf-8-sig") as f:
        lines = f.readlines()
        
    assert lines[0].strip() == "Название;Дата;Важность;Статус"
    assert lines[1].strip() == "Задача 1;2026-12-01;важная;В работе"
    assert lines[2].strip() == "Задача 2;;обычная;Выполнена"

def test_csv_import_valid_data(tmp_path):
    """Тест: Импорт корректного CSV файла"""
    csv_file = tmp_path / "import.csv"
    content = (
        "Название;Дата;Важность;Статус\n"
        "Купить хлеб;2026-12-01;обычная;В работе\n"
        "Позвонить маме;;важная;Выполнена\n"
    )
    csv_file.write_text(content, encoding="utf-8-sig")
    
    imported_tasks, errors = CSVManager.import_from_csv(str(csv_file), save_date=date(2026, 11, 16))
    
    assert len(imported_tasks) == 2
    assert len(errors) == 0
    assert imported_tasks[0].name == "Купить хлеб"
    assert imported_tasks[0].priority == Priority.NORMAL
    assert imported_tasks[1].name == "Позвонить маме"
    assert imported_tasks[1].priority == Priority.HIGH
    assert imported_tasks[1].is_completed is True

def test_csv_import_with_errors(tmp_path):
    """Тест: Импорт CSV с некорректными строками (считаем причины)"""
    csv_file = tmp_path / "bad_import.csv"
    content = (
        "Название;Дата;Важность;Статус\n"
        "Хорошая задача;2026-12-01;обычная;В работе\n"
        ";2026-12-01;обычная;В работе\n" # Пустое название
        "Задача с плохой датой;01.12.2026;обычная;В работе\n" # Неверный формат даты
        "Задача с плохой важностью;;супер-важная;В работе\n" # Неверная важность
        "Задача с плохим статусом;;обычная;Сделано\n" # Неверный статус
    )
    csv_file.write_text(content, encoding="utf-8-sig")
    
    imported_tasks, errors = CSVManager.import_from_csv(str(csv_file), save_date=date(2026, 11, 16))
    
    assert len(imported_tasks) == 1
    assert imported_tasks[0].name == "Хорошая задача"
    
        # Проверяем формирование ошибок
    assert len(imported_tasks) == 1
    assert imported_tasks[0].name == "Хорошая задача"
    
    # Ожидаем, что ошибки возвращаются списком строк, либо одна общая строка
    error_text = " ".join(errors) # Собираем всё в одну строку для проверки
    
    assert "Пропущено строк: 4" in error_text
    assert "пустое название – 1" in error_text
    assert "неверный формат даты – 1" in error_text
    assert "неизвестная важность – 1" in error_text
    assert "неизвестный статус – 1" in error_text



@patch('services.settings_manager.winreg')
def test_save_and_load_settings(mock_winreg):
    """Тест: Сохранение и чтение пути из реестра"""
    manager = SettingsManager()
    
    # Эмулируем, что в реестре ничего нет
    mock_winreg.OpenKey.side_effect = FileNotFoundError
    
    # Читаем путь по умолчанию
    default_path = manager.get_db_path()
    assert "Planner" in default_path
    assert "planner.db" in default_path

    # Сохраняем новый путь
    new_path = "C:\\CustomPath\\my_planner.db"
    manager.set_db_path(new_path)
    
    # Проверяем, что функция записи в реестр вызвалась
    mock_winreg.SetValueEx.assert_called()