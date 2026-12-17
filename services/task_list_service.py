from datetime import date
from domain.task import Task, Priority

class TaskListService:
    @staticmethod
    def filter_tasks(tasks: list, priority_value: str) -> list:
        if priority_value == "все":
            return list(tasks)
        return [t for t in tasks if t.priority.value == priority_value]

    @staticmethod
    def sort_tasks(tasks: list, sort_key: str) -> list:
        priority_order = {Priority.HIGH: 3, Priority.NORMAL: 2, Priority.LOW: 1}
        
        if sort_key == "По дате (старые)":
            return sorted(tasks, key=lambda x: x.calculated_date or date.max)
        elif sort_key == "По дате (новые)":
            return sorted(tasks, key=lambda x: x.calculated_date or date.min, reverse=True)
        elif sort_key == "По важности (убывание)":
            return sorted(tasks, key=lambda x: priority_order.get(x.priority, 0), reverse=True)
        elif sort_key == "По важности (возрастание)":
            return sorted(tasks, key=lambda x: priority_order.get(x.priority, 0))
        return list(tasks)

    @staticmethod
    def calculate_progress(tasks: list) -> tuple:
        total = len(tasks)
        completed = sum(1 for t in tasks if t.is_completed)
        return completed, total