import sqlite3
import shutil
import os
import time
from pathlib import Path
from datetime import date
from domain.task import Task, Priority

class DatabaseManager:
    def __init__(self, db_path: str, retry_delay_ms: int = 300000): # 5 минут = 300000 мс
        self.db_path = Path(db_path)
        self.bak_path = Path(str(self.db_path) + ".bak")
        self.tmp_path = Path(str(self.db_path) + ".tmp")
        self.lock_path = self.db_path.parent / "planner.lock"
        self.retry_delay_ms = retry_delay_ms
        
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self._create_lock()
        self._cleanup_tmp()
        self._init_db()

    def _create_lock(self):
        try:
            with open(self.lock_path, 'x') as f:
                f.write("locked")
        except FileExistsError:
            pass

    def _cleanup_tmp(self):
        if self.tmp_path.exists():
            try:
                os.remove(self.tmp_path)
            except OSError:
                pass

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    target_date TEXT,
                    days INTEGER,
                    priority TEXT NOT NULL,
                    is_completed BOOLEAN NOT NULL,
                    save_date TEXT NOT NULL
                )
            """)
            conn.commit()
        finally:
            conn.close()

    def save_tasks(self, tasks: list):
        """Атомарное сохранение с Retry"""
        def _do_save():
            if self.db_path.exists():
                shutil.copy2(self.db_path, self.bak_path)

            conn = None
            try:
                conn = sqlite3.connect(self.tmp_path)
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS tasks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        target_date TEXT,
                        days INTEGER,
                        priority TEXT NOT NULL,
                        is_completed BOOLEAN NOT NULL,
                        save_date TEXT NOT NULL
                    )
                """)
                cursor.execute("DELETE FROM tasks")
                for task in tasks:
                    cursor.execute("""
                        INSERT INTO tasks (name, target_date, days, priority, is_completed, save_date)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        task.name,
                        str(task.target_date) if task.target_date else None,
                        task.days, task.priority.value, task.is_completed, str(task.save_date)
                    ))
                conn.commit()
            finally:
                if conn: conn.close()

            os.replace(self.tmp_path, self.db_path)

        # Попытка записи с retry
        try:
            _do_save()
        except OSError:
            time.sleep(self.retry_delay_ms / 1000.0)
            try:
                _do_save() # Вторая попытка
            except OSError as e:
                if self.tmp_path.exists(): os.remove(self.tmp_path)
                raise e

    def load_tasks(self) -> list:
        if not self.db_path.exists(): return []
        tasks = []
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM tasks")
                for row in cursor.fetchall():
                    target_date = date.fromisoformat(row["target_date"]) if row["target_date"] else None
                    save_date = date.fromisoformat(row["save_date"])
                    tasks.append(Task(
                        name=row["name"], target_date=target_date, days=row["days"],
                        priority=Priority(row["priority"]), save_date=save_date,
                        is_completed=bool(row["is_completed"])
                    ))
        except sqlite3.DatabaseError:
            return [] # Восстановление обрабатывается в GUI через RecoveryService
        return tasks

    def close(self):
        if self.lock_path.exists():
            try: os.remove(self.lock_path)
            except OSError: pass