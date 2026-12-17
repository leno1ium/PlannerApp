from datetime import date, timedelta
from enum import Enum
from typing import List, Optional

class Priority(Enum):
    LOW = "малозначительная"
    NORMAL = "обычная"
    HIGH = "важная"

class Task:
    def __init__(self, name: str, target_date: Optional[date] = None, days: Optional[int] = None, 
                 priority: Priority = Priority.NORMAL, save_date: Optional[date] = None, is_completed: bool = False):
        self.raw_name = name
        self.name = name.strip() if name else ""
        self.target_date = target_date
        self.days = days
        self.priority = priority
        self.save_date = save_date or date.today()
        self.is_completed = is_completed
        self.errors: List[str] = []
        self.calculated_date: Optional[date] = None
        self._validate()

    def _validate(self):
        if not self.name:
            self.errors.append("Название не может быть пустым")
        if len(self.name) > 255:
            self.errors.append("Название ограничено 255 символами")
        if self.target_date is not None and self.days is not None:
            self.errors.append("Укажите либо дату, либо количество дней")
            
        if self.days is not None:
            if self.days < 0:
                self.errors.append("Количество дней не может быть отрицательным")
            elif self.days > 36500:
                self.errors.append("Количество дней не может превышать 36500")
            if 0 <= self.days <= 36500:
                self.calculated_date = self.save_date + timedelta(days=self.days)
        elif self.target_date is not None:
            self.calculated_date = self.target_date

        if self.calculated_date is not None and self.calculated_date < self.save_date:
            self.errors.append("Дата не может быть в прошлом")

    def is_valid(self) -> bool:
        return len(self.errors) == 0