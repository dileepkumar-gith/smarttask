from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

DEFAULT_CATEGORIES = ["Personal", "Education", "Work", "Shopping", "Health", "Other"]


class Category(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="categories")
    name = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"
        constraints = [models.UniqueConstraint(fields=["user", "name"], name="unique_category_per_user")]

    def __str__(self):
        return self.name


def create_default_categories(user):
    for name in DEFAULT_CATEGORIES:
        Category.objects.get_or_create(user=user, name=name)


class TaskQuerySet(models.QuerySet):
    def open(self):
        return self.exclude(status="completed")

    def today(self):
        return self.open().filter(due_date=timezone.localdate())

    def upcoming(self):
        return self.open().filter(due_date__gt=timezone.localdate())

    def overdue(self):
        now = timezone.localtime()
        return self.open().filter(
            Q(due_date__lt=now.date()) | Q(due_date=now.date(), due_time__lt=now.time())
        )


class Task(models.Model):
    class Priority(models.TextChoices):
        HIGH = "high", "High"
        MEDIUM = "medium", "Medium"
        LOW = "low", "Low"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tasks")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="tasks")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    due_date = models.DateField(null=True, blank=True)
    due_time = models.TimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    objects = TaskQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "status"]), models.Index(fields=["user", "due_date"])]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.status == self.Status.COMPLETED:
            if not self.completed_at:
                self.completed_at = timezone.now()
        else:
            self.completed_at = None
        super().save(*args, **kwargs)

    @property
    def is_overdue(self):
        if self.status == self.Status.COMPLETED or not self.due_date:
            return False
        now = timezone.localtime()
        if self.due_date < now.date():
            return True
        return bool(self.due_date == now.date() and self.due_time and self.due_time < now.time())