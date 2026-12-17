from django import forms
from django.utils import timezone

from accounts.forms import BootstrapMixin

from .models import Category, Task


class TaskForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "description", "category", "priority", "status", "due_date", "due_time"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "due_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        # Only the user's own categories can be chosen (prevents cross-user tampering).
        self.fields["category"].queryset = Category.objects.filter(user=user)
        self.fields["category"].required = False
        self.fields["category"].empty_label = "No category"

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 2:
            raise forms.ValidationError("Title must be at least 2 characters.")
        return title

    def clean_due_date(self):
        due = self.cleaned_data.get("due_date")
        if due and "due_date" in self.changed_data and due < timezone.localdate():
            raise forms.ValidationError("Due date cannot be in the past.")
        return due

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("due_time") and not cleaned.get("due_date"):
            self.add_error("due_date", "Choose a due date when setting a due time.")
        return cleaned

    def save(self, commit=True):
        task = super().save(commit=False)
        task.user = self.user
        if commit:
            task.save()
        return task


class QuickTaskForm(TaskForm):
    class Meta(TaskForm.Meta):
        fields = ["title", "category", "priority", "due_date"]


class CategoryForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["name"].widget.attrs["placeholder"] = "New category name"

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if Category.objects.filter(user=self.user, name__iexact=name).exists():
            raise forms.ValidationError("You already have a category with this name.")
        return name

    def save(self, commit=True):
        category = super().save(commit=False)
        category.user = self.user
        if commit:
            category.save()
        return category