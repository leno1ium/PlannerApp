import sys
import ctypes
from pathlib import Path
from datetime import date

from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QLabel, QTableView, QToolBar, QMessageBox, QCheckBox,
                               QHeaderView, QComboBox, QFileDialog, QDialog,
                               QFormLayout, QLineEdit, QDateEdit, QSpinBox, QDialogButtonBox, QMenu)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QAction, QFont, QShortcut, QKeySequence

from domain.task import Task, Priority
from database.manager import DatabaseManager
from services.settings_manager import SettingsManager
from services.csv_manager import CSVManager
from services.recovery_service import RecoveryService
from services.task_list_service import TaskListService
from ui.task_model import TaskTableModel


class TaskDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Новая задача")
        self.setModal(True)
        self.setFixedWidth(400)
        self.new_task = None
        self.save_date = date.today()

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        # 1. Название
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Введите название задачи...")
        self.name_input.setMaxLength(255)
        self.name_input.textChanged.connect(self.validate_form)
        form_layout.addRow("Название*:", self.name_input)

        # 2. Дата
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(QDate.currentDate())
        self.date_input.setSpecialValueText(" ")
        self.date_input.setMinimumDate(QDate.currentDate())
        self.date_input.setDate(self.date_input.minimumDate())
        self.date_input.dateChanged.connect(self.on_date_changed)
        form_layout.addRow("Дата:", self.date_input)

        # 3. Количество дней
        self.days_input = QSpinBox()
        self.days_input.setRange(-1, 36500)
        self.days_input.setSpecialValueText("Не задано")
        self.days_input.setValue(-1)
        self.days_input.valueChanged.connect(self.on_days_changed)
        form_layout.addRow("Дней:", self.days_input)

        # 4. Важность
        self.priority_input = QComboBox()
        self.priority_input.addItems(["малозначительная", "обычная", "важная"])
        self.priority_input.setCurrentText("обычная")
        form_layout.addRow("Важность:", self.priority_input)

        layout.addLayout(form_layout)

        # Кнопки
        self.button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.button_box.button(QDialogButtonBox.Save).setText("Сохранить")
        self.button_box.button(QDialogButtonBox.Cancel).setText("Отмена")
        self.button_box.accepted.connect(self.save_task)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

        esc_shortcut = QShortcut(QKeySequence("Esc"), self)
        esc_shortcut.activated.connect(self.reject)

        self.validate_form()

    def on_date_changed(self):
        if self.date_input.date() != self.date_input.minimumDate():
            self.days_input.setValue(-1)

    def on_days_changed(self):
        if self.days_input.value() != -1:
            self.date_input.setDate(self.date_input.minimumDate())

    def validate_form(self):
        name_valid = len(self.name_input.text().strip()) > 0
        self.button_box.button(QDialogButtonBox.Save).setEnabled(name_valid)

    def is_dirty(self):
        return (len(self.name_input.text().strip()) > 0 or 
                self.date_input.date() != self.date_input.minimumDate() or 
                self.days_input.value() != -1 or 
                self.priority_input.currentText() != "обычная")

    def reject(self):
        if self.is_dirty():
            reply = QMessageBox.question(self, "Подтверждение", 
                                         "Закрыть форму без сохранения? Введённые данные будут потеряны.",
                                         QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.No:
                return
        super().reject()

    def save_task(self):
        name = self.name_input.text().strip()
        target_date = None
        if self.date_input.date() != self.date_input.minimumDate():
            target_date = date(self.date_input.date().year(), self.date_input.date().month(), self.date_input.date().day())
                               
        days = None
        if self.days_input.value() != -1:
            days = self.days_input.value()

        priority_map = {"малозначительная": Priority.LOW, "обычная": Priority.NORMAL, "важная": Priority.HIGH}
        
        task = Task(name=name, target_date=target_date, days=days, 
                    priority=priority_map[self.priority_input.currentText()], save_date=self.save_date)
        
        if not task.is_valid():
            QMessageBox.warning(self, "Ошибка", "\n".join(task.errors))
            return

        self.new_task = task
        self.accept()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Планер")
        self.resize(800, 600)

        # 1. Защита от второго экземпляра
        self.mutex_name = "Global\\PlannerApp_SingleInstance_Mutex"
        self.mutex = ctypes.windll.kernel32.CreateMutexW(None, False, self.mutex_name)
        if ctypes.windll.kernel32.GetLastError() == 183: # ERROR_ALREADY_EXISTS
            QMessageBox.warning(self, "Внимание", "Приложение уже запущено!\nПроверьте панель задач.")
            sys.exit(0)

        self.settings = SettingsManager()
        db_path = self.settings.get_db_path()
        
        # 2. Инициализация БД с обработкой прав
        try:
            self.db = DatabaseManager(db_path)
        except PermissionError:
            QMessageBox.critical(self, "Ошибка", "Нет прав на запись в папку хранения данных. Выберите другую папку.")
            new_dir = QFileDialog.getExistingDirectory(self, "Выберите папку для хранения данных")
            if new_dir:
                new_db_path = str(Path(new_dir) / "planner.db")
                self.settings.set_db_path(new_db_path)
                self.db = DatabaseManager(new_db_path)
            else:
                QMessageBox.critical(self, "Критическая ошибка", "Без папки для хранения данных работа невозможна.")
                sys.exit(1)
                
        # 3. Восстановление
        recovery = RecoveryService(str(self.db.db_path))
        recovery.cleanup_corrupted()
        
        lock_path = Path(self.db.db_path).parent / "planner.lock"
        if lock_path.exists():
            if recovery.has_backup():
                reply = QMessageBox.question(self, "Восстановление", "Обнаружено аварийное завершение работы.\nВосстановить данные из последней резервной копии?",
                                             QMessageBox.Yes | QMessageBox.No)
                if reply == QMessageBox.Yes:
                    self.db.close()
                    recovery.restore_from_backup()
                    self.db = DatabaseManager(str(self.db.db_path))
                    QMessageBox.information(self, "Успех", "Данные успешно восстановлены из резервной копии.")
            else:
                QMessageBox.warning(self, "Внимание", "Резервная копия не найдена. Начинаем с пустого списка.")
            try: lock_path.unlink()
            except OSError: pass

        self.tasks = self.db.load_tasks()
        self.current_csv_path = None
        self.is_dirty = False

        self.init_ui()
        self.update_table()

    def init_ui(self):
        toolbar = QToolBar("Main Toolbar")
        self.addToolBar(toolbar)
        
        new_task_action = QAction("Новая задача", self)
        new_task_action.triggered.connect(self.add_new_task)
        toolbar.addAction(new_task_action)

        self.clear_action = QAction("Очистить список", self)
        self.clear_action.triggered.connect(self.clear_tasks)
        toolbar.addAction(self.clear_action)
        
        menubar = self.menuBar()
        file_menu = menubar.addMenu("Файл")
        
        save_as_action = QAction("Сохранить как...", self)
        save_as_action.triggered.connect(self.save_as)
        file_menu.addAction(save_as_action)
        
        open_action = QAction("Открыть...", self)
        open_action.triggered.connect(self.open_file)
        file_menu.addAction(open_action)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        self.progress_label = QLabel("Выполнено: 0 из 0")
        font = QFont()
        font.setPointSize(12)
        font.setBold(True)
        self.progress_label.setFont(font)
        main_layout.addWidget(self.progress_label)

        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Сортировка:"))
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["По умолчанию", "По дате (старые)", "По дате (новые)", "По важности (убывание)", "По важности (возрастание)"])
        self.sort_combo.currentIndexChanged.connect(self.update_table)
        filter_layout.addWidget(self.sort_combo)
        
        filter_layout.addWidget(QLabel("Фильтр:"))
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["все", "малозначительная", "обычная", "важная"])
        self.filter_combo.currentIndexChanged.connect(self.update_table)
        filter_layout.addWidget(self.filter_combo)
        filter_layout.addStretch()
        main_layout.addLayout(filter_layout)

        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)

        self.empty_label = QLabel("Пока ничего нет")
        self.empty_label.setAlignment(Qt.AlignCenter)
        empty_font = QFont()
        empty_font.setPointSize(14)
        self.empty_label.setFont(empty_font)
        self.empty_label.setStyleSheet("color: gray;")
        content_layout.addWidget(self.empty_label)

        self.model = TaskTableModel([])
        self.model.dataChanged.connect(self._on_model_check)
        
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.setSelectionMode(QTableView.SingleSelection)
        self.table.setEditTriggers(QTableView.NoEditTriggers)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)
        self.table.verticalHeader().setDefaultSectionSize(28)
        content_layout.addWidget(self.table)

        main_layout.addLayout(content_layout)
        main_layout.addStretch()

        # Горячие клавиши
        QShortcut(QKeySequence("Ctrl+N"), self).activated.connect(self.add_new_task)
        QShortcut(QKeySequence("Ctrl+S"), self).activated.connect(self.quick_save)
        QShortcut(QKeySequence("Ctrl+O"), self).activated.connect(self.open_file)
        QShortcut(QKeySequence("Delete"), self.table).activated.connect(self.delete_selected_task)

    def update_table(self):
        filtered = TaskListService.filter_tasks(self.tasks, self.filter_combo.currentText())
        sorted_tasks = TaskListService.sort_tasks(filtered, self.sort_combo.currentText())

        self.model.set_tasks(sorted_tasks)
        self._update_progress_and_empty_state(len(sorted_tasks))

    def _update_progress_and_empty_state(self, visible_count):
        completed, total = TaskListService.calculate_progress(self.tasks)
        self.progress_label.setText(f"Выполнено: {completed} из {total}")

        has_tasks = visible_count > 0
        self.table.setVisible(has_tasks)
        if not has_tasks:
            self.empty_label.setText("Ничего не найдено" if len(self.tasks) > 0 else "Пока ничего нет")
            self.empty_label.setVisible(True)
        else:
            self.empty_label.setVisible(False)
        self.clear_action.setEnabled(len(self.tasks) > 0)

    def _on_model_check(self, top_left, bottom_right, roles):
        """Срабатывает при клике на чекбокс в модели"""
        if Qt.CheckStateRole in roles:
            self.db.save_tasks(self.tasks)
            self.is_dirty = True
            # Обновляем зачеркивание названия
            self.model.dataChanged.emit(
                self.model.index(0, 1),
                self.model.index(max(0, self.model.rowCount() - 1), 1),
                [Qt.FontRole]
            )
            self._update_progress_and_empty_state(self.model.rowCount())

    def quick_save(self):
        """Быстрое сохранение (Ctrl+S)"""
        if self.current_csv_path:
            try:
                CSVManager.export_to_csv(self.current_csv_path, self.tasks)
                self.is_dirty = False
                QMessageBox.information(self, "Успех", f"Задачи успешно сохранены в:\n{self.current_csv_path}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить файл:\n{e}")
        else:
            self.save_as()

    def add_new_task(self):
        dialog = TaskDialog(self)
        if dialog.exec() == QDialog.Accepted:
            self.tasks.append(dialog.new_task)
            self.db.save_tasks(self.tasks)
            self.is_dirty = True
            self.update_table()

    def clear_tasks(self):
        reply = QMessageBox.question(self, "Подтверждение", "Вы уверены, что хотите удалить ВСЕ задачи?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.tasks = []
            self.db.save_tasks(self.tasks)
            self.is_dirty = True
            self.update_table()

    def delete_selected_task(self):
        selected = self.table.selectionModel().selectedRows()
        if not selected: return
        
        row = selected[0].row()
        task_to_delete = self.model.tasks[row]
        
        display_name = task_to_delete.name if len(task_to_delete.name) <= 50 else task_to_delete.name[:50] + "..."
        reply = QMessageBox.question(self, "Удаление", f"Удалить задачу «{display_name}»? Действие необратимо.", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.tasks.remove(task_to_delete)
            self.db.save_tasks(self.tasks)
            self.is_dirty = True
            self.update_table()

    def show_context_menu(self, pos):
        index = self.table.indexAt(pos)
        if not index.isValid(): return
            
        menu = QMenu(self)
        task = self.model.tasks[index.row()]
        
        delete_action = QAction("Удалить", self)
        delete_action.triggered.connect(self.delete_selected_task)
        menu.addAction(delete_action)
        
        status_text = "Снять отметку" if task.is_completed else "Пометить выполненной"
        status_action = QAction(status_text, self)
        status_action.triggered.connect(lambda: self.toggle_task_status_from_menu(task))
        menu.addAction(status_action)
        
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def toggle_task_status_from_menu(self, task):
        task.is_completed = not task.is_completed
        self.db.save_tasks(self.tasks)
        self.is_dirty = True
        self.update_table()

    def save_as(self):
        filepath, _ = QFileDialog.getSaveFileName(self, "Сохранить как...", "", "CSV файлы (*.csv)")
        if filepath:
            try:
                CSVManager.export_to_csv(filepath, self.tasks)
                self.current_csv_path = filepath
                self.is_dirty = False
                QMessageBox.information(self, "Успех", "Задачи успешно сохранены в файл.")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить файл:\n{e}")

    def open_file(self):
        if self.tasks:
            msg = "Текущий список будет заменён содержимым файла. Продолжить?"
            if self.is_dirty: msg += "\n\nИзменения с момента последнего экспорта будут потеряны."
            reply = QMessageBox.question(self, "Подтверждение", msg, QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.No: return

        filepath, _ = QFileDialog.getOpenFileName(self, "Открыть...", "", "CSV файлы (*.csv)")
        if filepath:
            try:
                new_tasks, errors = CSVManager.import_from_csv(filepath, save_date=date.today())
                
                if not new_tasks:
                    QMessageBox.warning(self, "Ошибка", "Не загружено ни одной корректной задачи.\n" + "\n".join(errors))
                    return
                
                self.tasks = new_tasks
                self.db.save_tasks(self.tasks)
                self.current_csv_path = filepath
                self.is_dirty = False
                self.update_table()
                
                if errors: QMessageBox.warning(self, "Импорт завершен с ошибками", "\n".join(errors))
                else: QMessageBox.information(self, "Успех", "Данные успешно загружены.")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось прочитать файл:\n{e}")

    def closeEvent(self, event):
        self.db.close()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())