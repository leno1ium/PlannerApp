import os
import sqlite3
import pytest
import time
from pathlib import Path
from domain.task import Task, Priority
from database.manager import DatabaseManager

@pytest.fixture
def temp_db_dir(tmp_path):
    """Фикстура pytest: создает временную папку для каждого теста"""
    return tmp_path

def test_init_creates_database_and_table(temp_db_dir):
    """Тест: Инициализация создает файл БД и таблицу"""
    db_file = temp_db_dir / "planner.db"
    db = DatabaseManager(str(db_file))
    
    assert db_file.exists()
    
    # Проверяем, что таблица создана
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='tasks'")
    assert cursor.fetchone() is not None
    conn.close()

def test_lock_file_creation_and_removal(temp_db_dir):
    """Тест: Файл блокировки создается при старте и удаляется при закрытии"""
    db_file = temp_db_dir / "planner.db"
    lock_file = temp_db_dir / "planner.lock"
    
    db = DatabaseManager(str(db_file))
    assert lock_file.exists()  # Файл должен создаться
    
    db.close()
    assert not lock_file.exists()  # Файл должен удалиться

def test_atomic_save_and_backup(temp_db_dir):
    """Тест: Атомарная запись создает .bak и не оставляет .tmp"""
    db_file = temp_db_dir / "planner.db"
    bak_file = temp_db_dir / "planner.db.bak"
    tmp_file = temp_db_dir / "planner.db.tmp"
    
    db = DatabaseManager(str(db_file))
    
    # Сохраняем задачу
    task = Task(name="Тестовая задача", save_date=time.strftime("%Y-%m-%d"))
    db.save_tasks([task])
    
    # Проверяем, что временный файл удален после успешной записи
    assert not tmp_file.exists()
    
    # Делаем еще одно сохранение, чтобы появился .bak
    task2 = Task(name="Вторая задача")
    db.save_tasks([task, task2])
    
    # Проверяем, что бэкап создался
    assert bak_file.exists()
    db.close()

def test_save_and_load_tasks(temp_db_dir):
    """Тест: Задачи корректно сохраняются и загружаются из БД"""
    db_file = temp_db_dir / "planner.db"
    db = DatabaseManager(str(db_file))
    
    task1 = Task(name="Купить хлеб", priority=Priority.HIGH)
    task2 = Task(name="Помыть посуду", is_completed=True)
    
    db.save_tasks([task1, task2])
    
    loaded_tasks = db.load_tasks()
    assert len(loaded_tasks) == 2
    assert loaded_tasks[0].name == "Купить хлеб"
    assert loaded_tasks[0].priority == Priority.HIGH
    assert loaded_tasks[1].is_completed is True
    
    db.close()