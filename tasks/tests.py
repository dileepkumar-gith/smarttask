from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Task


class BaseTaskTest(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", "a@example.com", "Str0ng!Pass99")
        self.bob = User.objects.create_user("bob", "b@example.com", "Str0ng!Pass99")
        self.cat = Category.objects.create(user=self.alice, name="Work")
        self.client.login(username="alice", password="Str0ng!Pass99")
        self.today = timezone.localdate()

    def make(self, user=None, **kwargs):
        data = {"user": user or self.alice, "title": "Sample task"}
        data.update(kwargs)
        return Task.objects.create(**data)

    def form_data(self, **overrides):
        data = {
            "title": "Write report", "description": "Quarterly", "category": self.cat.pk,
            "priority": "high", "status": "pending",
            "due_date": (self.today + timedelta(days=1)).isoformat(), "due_time": "",
        }
        data.update(overrides)
        return data


class CrudTests(BaseTaskTest):
    def test_create_task(self):
        resp = self.client.post(reverse("task_create"), self.form_data())
        self.assertRedirects(resp, reverse("task_list"))
        task = Task.objects.get(title="Write report")
        self.assertEqual(task.user, self.alice)

    def test_past_due_date_rejected_on_create(self):
        data = self.form_data(due_date=(self.today - timedelta(days=1)).isoformat())
        resp = self.client.post(reverse("task_create"), data)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Task.objects.count(), 0)

    def test_time_without_date_rejected(self):
        resp = self.client.post(reverse("task_create"), self.form_data(due_date="", due_time="10:00"))
        self.assertEqual(Task.objects.count(), 0)
        self.assertEqual(resp.status_code, 200)

    def test_edit_task(self):
        task = self.make()
        resp = self.client.post(reverse("task_update", args=[task.pk]), self.form_data(title="Updated"))
        self.assertRedirects(resp, reverse("task_detail", args=[task.pk]))
        task.refresh_from_db()
        self.assertEqual(task.title, "Updated")

    def test_delete_task(self):
        task = self.make()
        self.client.post(reverse("task_delete", args=[task.pk]))
        self.assertFalse(Task.objects.filter(pk=task.pk).exists())

    def test_delete_requires_post(self):
        task = self.make()
        self.assertEqual(self.client.get(reverse("task_delete", args=[task.pk])).status_code, 405)

    def test_toggle_complete_sets_and_clears_timestamp(self):
        task = self.make()
        self.client.post(reverse("task_toggle", args=[task.pk]))
        task.refresh_from_db()
        self.assertEqual(task.status, "completed")
        self.assertIsNotNone(task.completed_at)
        self.client.post(reverse("task_toggle", args=[task.pk]))
        task.refresh_from_db()
        self.assertEqual(task.status, "pending")
        self.assertIsNone(task.completed_at)

    def test_quick_add(self):
        resp = self.client.post(reverse("task_quick_add"), {"title": "Quick one", "priority": "low", "due_date": "", "category": ""})
        self.assertRedirects(resp, reverse("dashboard"))
        self.assertTrue(Task.objects.filter(title="Quick one", user=self.alice).exists())


class SecurityTests(BaseTaskTest):
    def test_cannot_access_other_users_task(self):
        bobs = self.make(user=self.bob, title="Bob private")
        for name in ("task_detail", "task_update"):
            self.assertEqual(self.client.get(reverse(name, args=[bobs.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("task_delete", args=[bobs.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("task_toggle", args=[bobs.pk])).status_code, 404)
        self.assertTrue(Task.objects.filter(pk=bobs.pk).exists())

    def test_task_lists_only_show_own_tasks(self):
        self.make(user=self.bob, title="Bob private")
        self.make(title="Alice visible")
        resp = self.client.get(reverse("task_list"))
        self.assertContains(resp, "Alice visible")
        self.assertNotContains(resp, "Bob private")

    def test_cannot_assign_other_users_category(self):
        bobs_cat = Category.objects.create(user=self.bob, name="Secret")
        resp = self.client.post(reverse("task_create"), self.form_data(category=bobs_cat.pk))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Task.objects.count(), 0)

    def test_cannot_delete_other_users_category(self):
        bobs_cat = Category.objects.create(user=self.bob, name="Secret")
        self.assertEqual(self.client.post(reverse("category_delete", args=[bobs_cat.pk])).status_code, 404)

    def test_login_required_everywhere(self):
        self.client.logout()
        for name in ("task_list", "task_today", "task_upcoming", "task_completed", "task_create", "categories", "settings"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 302, name)

    def test_open_redirect_blocked(self):
        task = self.make()
        resp = self.client.post(reverse("task_toggle", args=[task.pk]), {"next": "https://evil.example.com"})
        self.assertRedirects(resp, reverse("task_list"))


class FilterTests(BaseTaskTest):
    def setUp(self):
        super().setUp()
        self.make(title="Buy milk", priority="low", status="pending")
        self.make(title="Finish report", priority="high", status="in_progress", category=self.cat)
        self.make(title="Old chore", priority="medium", status="completed")

    def titles(self, **params):
        resp = self.client.get(reverse("task_list"), params)
        return [t.title for t in resp.context["tasks"]]

    def test_search(self):
        self.assertEqual(self.titles(q="milk"), ["Buy milk"])

    def test_filter_priority(self):
        self.assertEqual(self.titles(priority="high"), ["Finish report"])

    def test_filter_status(self):
        self.assertEqual(self.titles(status="completed"), ["Old chore"])

    def test_filter_category(self):
        self.assertEqual(self.titles(category=self.cat.pk), ["Finish report"])

    def test_invalid_filter_values_are_ignored(self):
        self.assertEqual(len(self.titles(priority="bogus", category="abc")), 3)

    def test_sort_priority(self):
        self.assertEqual(self.titles(sort="priority"), ["Finish report", "Old chore", "Buy milk"])

    def test_sort_oldest_and_newest(self):
        self.assertEqual(self.titles(sort="oldest")[0], "Buy milk")
        self.assertEqual(self.titles(sort="newest")[0], "Old chore")


class DueDateAndDashboardTests(BaseTaskTest):
    def test_overdue_today_upcoming(self):
        self.make(title="Late", due_date=self.today - timedelta(days=2))
        self.make(title="Now", due_date=self.today)
        self.make(title="Soon", due_date=self.today + timedelta(days=3))
        self.make(title="Late but done", due_date=self.today - timedelta(days=2), status="completed")
        qs = Task.objects.filter(user=self.alice)
        self.assertEqual([t.title for t in qs.overdue()], ["Late"])
        self.assertEqual([t.title for t in qs.today()], ["Now"])
        self.assertEqual([t.title for t in qs.upcoming()], ["Soon"])

    def test_dashboard_statistics(self):
        self.make(title="A", status="completed")
        self.make(title="B", due_date=self.today - timedelta(days=1))
        self.make(title="C")
        self.make(user=self.bob, title="Bob's")
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.context["total"], 3)
        self.assertEqual(resp.context["completed"], 1)
        self.assertEqual(resp.context["pending"], 2)
        self.assertEqual(resp.context["overdue"], 1)
        self.assertEqual(resp.context["progress"], 33)

    def test_empty_dashboard(self):
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.context["progress"], 0)


class CategoryTests(BaseTaskTest):
    def test_create_custom_category(self):
        self.client.post(reverse("categories"), {"name": "Hobbies"})
        self.assertTrue(Category.objects.filter(user=self.alice, name="Hobbies").exists())

    def test_duplicate_category_rejected(self):
        self.client.post(reverse("categories"), {"name": "work"})
        self.assertEqual(Category.objects.filter(user=self.alice, name__iexact="work").count(), 1)

    def test_deleting_category_keeps_tasks(self):
        task = self.make(category=self.cat)
        self.client.post(reverse("category_delete", args=[self.cat.pk]))
        task.refresh_from_db()
        self.assertIsNone(task.category)