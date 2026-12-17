import shutil
from pathlib import Path
from datetime import datetime

class RecoveryService:
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.bak_path = Path(str(self.db_path) + ".bak")

    def has_backup(self) -> bool:
        return self.bak_path.exists()

    def restore_from_backup(self) -> bool:
        """Восстановление из .bak"""
        if not self.has_backup():
            return False
        
        # 1. Переименовываем поврежденный файл
        if self.db_path.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            corrupted_path = Path(str(self.db_path) + f".corrupted_{timestamp}")
            try:
                self.db_path.rename(corrupted_path)
            except OSError:
                pass # Если не удалось переименовать, просто перезапишем
        
        # 2. Копируем .bak -> planner.db
        shutil.copy2(self.bak_path, self.db_path)
        return True

    def cleanup_corrupted(self):
        """Удаление старых .corrupted при успешном старте"""
        parent = self.db_path.parent
        for file in parent.glob("planner.db.corrupted_*"):
            try:
                file.unlink()
            except OSError:
                pass