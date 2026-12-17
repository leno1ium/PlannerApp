import os
import pytest
from pathlib import Path
from datetime import date, timedelta
from unittest.mock import patch, MagicMock
from domain.task import Task, Priority
from database.manager import DatabaseManager
from services.recovery_service import RecoveryService
from services.task_list_service import TaskListService

def test_recovery_restores_from_backup(tmp_path):
    db_file = tmp_path / "planner.db"
    bak_file = tmp_path / "planner.db.bak"
    
    db_file.write_text("corrupted_data")
    bak_file.write_text("valid_data")
    
    svc = RecoveryService(str(db_file))
    assert svc.has_backup() is True
    assert svc.restore_from_backup() is True
    
    # Поврежденный должен быть переименован
    corrupted = list(tmp_path.glob("planner.db.corrupted_*"))
    assert len(corrupted) == 1
    assert corrupted[0].read_text() == "corrupted_data"
    assert db_file.read_text() == "valid_data"

def test_recovery_cleanup_old_corrupted(tmp_path):
    (tmp_path / "planner.db").write_text("valid")
    (tmp_path / "planner.db.corrupted_20230101_000000").write_text("old_bad")
    
    svc = RecoveryService(str(tmp_path / "planner.db"))
    svc.cleanup_corrupted()
    
    assert len(list(tmp_path.glob("planner.db.corrupted_*"))) == 0

def test_sort_by_date_puts_undated_at_end():
    t1 = Task(name="A", target_date=date(2026, 1, 1), save_date=date(2025, 1, 1))
    t2 = Task(name="B", save_date=date(2025, 1, 1))
    
    res = TaskListService.sort_tasks([t2, t1], "По дате (старые)")
    assert res[0].name == "A"
    assert res[1].name == "B"

def test_calculate_progress():
    tasks = [
        Task(name="A", is_completed=True, save_date=date.today()),
        Task(name="B", is_completed=False, save_date=date.today()),
    ]
    completed, total = TaskListService.calculate_progress(tasks)
    assert completed == 1
    assert total == 2

@patch("os.replace")
def test_save_retries_on_error(mock_replace, tmp_path):
    # Настраиваем мок, чтобы первая попытка упала, а вторая прошла
    mock_replace.side_effect = [PermissionError("busy"), None]
    
    db = DatabaseManager(str(tmp_path / "planner.db"), retry_delay_ms=10) # 10мс для теста
    task = Task(name="Test", save_date=date.today())
    
    # Не должно выбросить исключение
    db.save_tasks([task])
    
    # Проверяем, что os.replace вызывался 2 раза (1 падение + 1 успех)
    assert mock_replace.call_count == 2
    db.close()