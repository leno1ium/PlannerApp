"""TC-REC-03,04,05,09; DEF-04."""
from services.recovery_service import RecoveryService


class TestRecovery:
    def test_has_backup(self, tmp_path):                    # TC-REC-09
        svc = RecoveryService(str(tmp_path / "planner.db"))
        assert not svc.has_backup()
        (tmp_path / "planner.db.bak").write_text("x")
        assert svc.has_backup()

    def test_has_backup_only_existence(self, tmp_path):     # DEF-04
        svc = RecoveryService(str(tmp_path / "planner.db"))
        (tmp_path / "planner.db.bak").write_bytes(b"garbage")
        assert svc.has_backup()

    def test_restore_renames_corrupted(self, tmp_path):     # TC-REC-03, 04
        db = tmp_path / "planner.db"
        bak = tmp_path / "planner.db.bak"
        db.write_bytes(b"corrupt")
        bak.write_bytes(b"good")
        RecoveryService(str(db)).restore_from_backup()
        assert len(list(tmp_path.glob("planner.db.corrupted_*"))) == 1
        assert db.read_bytes() == b"good"

    def test_cleanup_removes_old_corrupted(self, tmp_path): # TC-REC-05
        (tmp_path / "planner.db.corrupted_20260101_000000").write_bytes(b"old")
        RecoveryService(str(tmp_path / "planner.db")).cleanup_corrupted()
        assert not list(tmp_path.glob("planner.db.corrupted_*"))
