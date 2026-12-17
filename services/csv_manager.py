import csv
from datetime import date
from collections import Counter
from domain.task import Task, Priority

class CSVManager:
    @staticmethod
    def export_to_csv(filepath: str, tasks: list):
        with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["Название", "Дата", "Важность", "Статус"])
            for task in tasks:
                date_str = str(task.calculated_date) if task.calculated_date else ""
                status_str = "Выполнена" if task.is_completed else "В работе"
                writer.writerow([task.name, date_str, task.priority.value, status_str])

    @staticmethod
    def import_from_csv(filepath: str, save_date: date) -> tuple:
        tasks = []
        errors_counter = Counter()
        priority_map = {"малозначительная": Priority.LOW, "обычная": Priority.NORMAL, "важная": Priority.HIGH}
        status_map = {"В работе": False, "Выполнена": True}

        with open(filepath, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f, delimiter=";")
            next(reader, None)
            for row in reader:
                if not row or len(row) < 4: continue
                name, date_str, priority_str, status_str = row[0], row[1], row[2], row[3]
                
                if not name.strip():
                    errors_counter["пустое название"] += 1; continue
                if len(name.strip()) > 255:
                    errors_counter["название длиннее 255 символов"] += 1; continue
                    
                target_date = None
                if date_str.strip():
                    try:
                        target_date = date.fromisoformat(date_str.strip())
                        if target_date < save_date:
                            errors_counter["дата в прошлом"] += 1; continue
                    except ValueError:
                        errors_counter["неверный формат даты"] += 1; continue
                        
                if priority_str not in priority_map:
                    errors_counter["неизвестная важность"] += 1; continue
                if status_str not in status_map:
                    errors_counter["неизвестный статус"] += 1; continue
                    
                tasks.append(Task(
                    name=name.strip(), target_date=target_date, priority=priority_map[priority_str],
                    save_date=save_date, is_completed=status_map[status_str]
                ))
                
        error_messages = []
        total_skipped = sum(errors_counter.values())
        if total_skipped > 0:
            reasons_str = ", ".join([f"{reason} – {count}" for reason, count in errors_counter.items()])
            error_messages.append(f"Пропущено строк: {total_skipped}. Причины: {reasons_str}.")
                
        return tasks, error_messages