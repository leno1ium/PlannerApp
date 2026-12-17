from PySide6.QtCore import QAbstractTableModel, Qt, QModelIndex
from PySide6.QtGui import QFont

class TaskTableModel(QAbstractTableModel):
    HEADERS = ["", "Название", "Дата", "Важность"]

    def __init__(self, tasks=None):
        super().__init__()
        self.tasks = tasks or []

    def rowCount(self, parent=QModelIndex()):
        return len(self.tasks)

    def columnCount(self, parent=QModelIndex()):
        return 4

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        task = self.tasks[index.row()]
        col = index.column()

        if role == Qt.DisplayRole:
            if col == 1:
                return task.name
            if col == 2:
                return str(task.calculated_date) if task.calculated_date else ""
            if col == 3:
                return task.priority.value
        elif role == Qt.CheckStateRole and col == 0:
            return Qt.Checked if task.is_completed else Qt.Unchecked
        elif role == Qt.FontRole and col == 1:
            f = QFont()
            f.setStrikeOut(task.is_completed)
            return f
        return None

    def setData(self, index, value, role=Qt.EditRole):
        if role == Qt.CheckStateRole and index.column() == 0:
            # В PySide6 значение может приходить как int, приводим безопасно
            is_checked = (int(value) == Qt.Checked.value) if isinstance(value, int) else (value == Qt.Checked)
            self.tasks[index.row()].is_completed = is_checked
            self.dataChanged.emit(index, index, [role])
            return True
        return False

    def flags(self, index):
        flags = super().flags(index)
        if index.column() == 0:
            flags |= Qt.ItemIsUserCheckable
        return flags

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self.HEADERS[section]
        return None

    def set_tasks(self, tasks):
        self.beginResetModel()
        self.tasks = tasks
        self.endResetModel()