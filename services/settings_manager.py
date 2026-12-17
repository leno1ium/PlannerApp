import winreg
import os
from pathlib import Path

class SettingsManager:
    def __init__(self):
        self.reg_path = r"Software\Planner"
        self.key_name = "DbPath"

    def get_db_path(self) -> str:
        """Получить путь к БД. Если в реестре нет, вернуть путь по умолчанию."""
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.reg_path) as key:
                value, _ = winreg.QueryValueEx(key, self.key_name)
                if value:
                    return value
        except FileNotFoundError:
            pass # Ключа нет, используем путь по умолчанию
            
        # Путь по умолчанию: %APPDATA%\Planner\planner.db
        appdata = os.getenv("APPDATA")
        if not appdata:
            # Резервный вариант, если APPDATA почему-то нет
            appdata = str(Path.home())
        return str(Path(appdata) / "Planner" / "planner.db")

    def set_db_path(self, path: str):
        """Сохранить путь в реестр"""
        # Создаем ключ, если его нет
        try:
            key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, self.reg_path)
            winreg.SetValueEx(key, self.key_name, 0, winreg.REG_SZ, path)
            winreg.CloseKey(key)
        except Exception as e:
            print(f"Ошибка записи в реестр: {e}")