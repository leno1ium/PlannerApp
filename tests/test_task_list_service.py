"""TC-SORT-03..07; TC-PROG-01..09."""
from datetime import date
from domain.task import Task, Priority
from services.task_list_service import TaskListService


class TestSort:
    def test_date_old_first_no_date_end(self):              # TC-SORT-03
        d1 = Task("a", target_date=date(2026, 1, 1))
        d2 = Task("b", target_date=date(2026, 2, 1))
        nd = Task("c")
        r = TaskListService.sort_tasks([nd, d2, d1], "По дате (старые)")
        assert [t.name for t in r] == ["a", "b", "c"]

    def test_date_new_first_no_date_end(self):              # TC-SORT-04
        d1 = Task("a", target_date=date(2026, 1, 1))
        d2 = Task("b", target_date=date(2026, 2, 1))
        nd = Task("c")
        r = TaskListService.sort_tasks([nd, d1, d2], "По дате (новые)")
        assert [t.name for t in r] == ["b", "a", "c"]

    def test_priority_desc(self):                           # TC-SORT-05
        h = Task("h", priority=Priority.HIGH)
        n = Task("n", priority=Priority.NORMAL)
        l = Task("l", priority=Priority.LOW)
        r = TaskListService.sort_tasks([l, n, h], "По важности (убывание)")
        assert [t.name for t in r] == ["h", "n", "l"]

    def test_priority_asc(self):                            # TC-SORT-05
        h = Task("h", priority=Priority.HIGH)
        n = Task("n", priority=Priority.NORMAL)
        l = Task("l", priority=Priority.LOW)
        r = TaskListService.sort_tasks([h, n, l], "По важности (возрастание)")
        assert [t.name for t in r] == ["l", "n", "h"]


class TestFilter:
    def test_filter_all(self):                              # TC-SORT-06
        tasks = [Task("a", priority=Priority.HIGH), Task("b", priority=Priority.LOW)]
        assert len(TaskListService.filter_tasks(tasks, "все")) == 2

    def test_filter_high(self):                             # TC-SORT-07
        tasks = [Task("a", priority=Priority.HIGH), Task("b", priority=Priority.LOW)]
        r = TaskListService.filter_tasks(tasks, "важная")
        assert len(r) == 1 and r[0].name == "a"


class TestProgress:
    def test_progress_counts_all(self):                     # TC-PROG-04..08
        tasks = [Task("a", is_completed=True), Task("b", is_completed=False)]
        assert TaskListService.calculate_progress(tasks) == (1, 2)

    def test_progress_empty(self):                          # TC-PROG-02
        assert TaskListService.calculate_progress([]) == (0, 0)
