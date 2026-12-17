"""TC-DATA-01..07; TC-DATA-10; TC-ENV-11; TC-REC-01,02,12."""
import pytest
from datetime import date
from domain.task import Task
from database.manager import DatabaseManager


class TestDatabaseManager:
    def test_creates_db(self, tmp_path):                    # TC-DATA-01
        db = DatabaseManager(str(tmp_path / "planner.db"))
        assert (tmp_path / "planner.db").exists()
        db.close()

    def test_creates_lock_on_init(self, tmp_path):          # TC-ENV-11 -> DEF-01
        db = DatabaseManager(str(tmp_path / "planner.db"))
        assert (tmp_path / "planner.lock").exists()
        db.close()

    def test_save_creates_bak(self, tmp_path):              # TC-DATA-03
        db = DatabaseManager(str(tmp_path / "planner.db"))
        db.save_tasks([Task("x")])
        db.save_tasks([Task("y")])
        assert (tmp_path / "planner.db.bak").exists()
        db.close()

    def test_one_latest_bak(self, tmp_path):                # TC-DATA-04
        db = DatabaseManager(str(tmp_path / "planner.db"))
        db.save_tasks([Task("x")])
        db.save_tasks([Task("y")])
        db.save_tasks([Task("z")])
        baks = list(tmp_path.glob("planner.db.bak*"))
        assert len(baks) == 1
        db.close()

    def test_cleanup_tmp_on_start(self, tmp_path):          # TC-DATA-07
        (tmp_path / "planner.db.tmp").write_text("junk")
        db = DatabaseManager(str(tmp_path / "planner.db"))
        assert not (tmp_path / "planner.db.tmp").exists()
        db.close()

    def test_load_roundtrip(self, tmp_path):                # TC-DATA-10
        db = DatabaseManager(str(tmp_path / "planner.db"))
        db.save_tasks([Task("x", days=5, save_date=date(2026, 1, 15))])
        db.close()
        db2 = DatabaseManager(str(tmp_path / "planner.db"))
        tasks = db2.load_tasks()
        assert len(tasks) == 1 and tasks[0].name == "x"
        db2.close()

    def test_load_corrupt_returns_empty(self, tmp_path):    # TC-REC-02 -> DEF-02
        (tmp_path / "planner.db").write_bytes(b"not a database")
        db = DatabaseManager(str(tmp_path / "planner.db"))
        assert db.load_tasks() == []
        db.close()

    def test_close_removes_lock(self, tmp_path):            # TC-REC-12
        db = DatabaseManager(str(tmp_path / "planner.db"))
        db.close()
        assert not (tmp_path / "planner.lock").exists()
