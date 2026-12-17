from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Case, Count, F, IntegerField, When
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CategoryForm, QuickTaskForm, TaskForm
from .models import Category, Task


def _safe_next(request, default="task_list"):
    target = request.POST.get("next", "")
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return target
    return default


def _apply_filters(request, qs):
    g = request.GET
    q = g.get("q", "").strip()
    if q:
        qs = qs.filter(title__icontains=q)
    if g.get("priority") in Task.Priority.values:
        qs = qs.filter(priority=g["priority"])
    if g.get("status") in Task.Status.values:
        qs = qs.filter(status=g["status"])
    if g.get("category", "").isdigit():
        qs = qs.filter(category_id=int(g["category"]))

    today = timezone.localdate()
    due = g.get("due")
    if due == "today":
        qs = qs.filter(due_date=today)
    elif due == "week":
        qs = qs.filter(due_date__range=(today, today + timedelta(days=7)))
    elif due == "overdue":
        qs = qs.overdue()
    elif due == "none":
        qs = qs.filter(due_date__isnull=True)

    sort = g.get("sort", "newest")
    if sort == "oldest":
        qs = qs.order_by("created_at")
    elif sort == "priority":
        rank = Case(
            When(priority="high", then=0),
            When(priority="medium", then=1),
            default=2,
            output_field=IntegerField(),
        )
        qs = qs.annotate(prio_rank=rank).order_by("prio_rank", "-created_at")
    elif sort == "due":
        qs = qs.order_by(F("due_date").asc(nulls_last=True), F("due_time").asc(nulls_last=True))
    else:
        qs = qs.order_by("-created_at")
    return qs


def _render_list(request, qs, title, active, empty_message):
    tasks = _apply_filters(request, qs.select_related("category"))
    return render(
        request,
        "tasks/task_list.html",
        {
            "tasks": tasks,
            "page_title": title,
            "active": active,
            "empty_message": empty_message,
            "categories": Category.objects.filter(user=request.user),
            "priority_choices": Task.Priority.choices,
            "status_choices": Task.Status.choices,
            "current": request.GET,
        },
    )


@login_required
def dashboard(request):
    user = request.user
    tasks = Task.objects.filter(user=user)
    total = tasks.count()
    completed = tasks.filter(status=Task.Status.COMPLETED).count()
    hour = timezone.localtime().hour
    greeting = "Good Morning" if hour < 12 else "Good Afternoon" if hour < 17 else "Good Evening"
    context = {
        "active": "dashboard",
        "greeting": greeting,
        "total": total,
        "completed": completed,
        "pending": total - completed,
        "overdue": tasks.overdue().count(),
        "progress": round(completed / total * 100) if total else 0,
        "today_tasks": tasks.today().select_related("category")[:6],
        "upcoming_tasks": tasks.upcoming().select_related("category").order_by("due_date", "due_time")[:5],
        "recent_tasks": tasks.select_related("category")[:5],
        "quick_form": QuickTaskForm(user=user),
    }
    return render(request, "tasks/dashboard.html", context)


@login_required
def task_list(request):
    return _render_list(request, Task.objects.filter(user=request.user), "My Tasks", "tasks",
                        "No tasks found. Create your first task to get started.")


@login_required
def task_today(request):
    return _render_list(request, Task.objects.filter(user=request.user).today(), "Today", "today",
                        "Nothing due today. Enjoy your day!")


@login_required
def task_upcoming(request):
    return _render_list(request, Task.objects.filter(user=request.user).upcoming(), "Upcoming", "upcoming",
                        "No upcoming tasks scheduled.")


@login_required
def task_completed(request):
    qs = Task.objects.filter(user=request.user, status=Task.Status.COMPLETED)
    return _render_list(request, qs, "Completed", "completed", "No completed tasks yet.")


@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    return render(request, "tasks/task_detail.html", {"task": task, "active": "tasks"})


@login_required
def task_create(request):
    form = TaskForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Task created successfully.")
        return redirect("task_list")
    return render(request, "tasks/task_form.html", {"form": form, "heading": "New Task", "active": "tasks"})


@login_required
@require_POST
def task_quick_add(request):
    form = QuickTaskForm(request.POST, user=request.user)
    if form.is_valid():
        form.save()
        messages.success(request, "Task added.")
    else:
        errors = "; ".join(e for errs in form.errors.values() for e in errs)
        messages.error(request, f"Could not add task: {errors}")
    return redirect("dashboard")


@login_required
def task_update(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    form = TaskForm(request.POST or None, instance=task, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Task updated.")
        return redirect("task_detail", pk=task.pk)
    return render(request, "tasks/task_form.html", {"form": form, "heading": "Edit Task", "active": "tasks"})


@login_required
@require_POST
def task_delete(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    task.delete()
    messages.success(request, "Task deleted.")
    return redirect(_safe_next(request))


@login_required
@require_POST
def task_toggle(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    if task.status == Task.Status.COMPLETED:
        task.status = Task.Status.PENDING
        messages.info(request, "Task marked as pending.")
    else:
        task.status = Task.Status.COMPLETED
        messages.success(request, "Task completed. Nice work!")
    task.save()
    return redirect(_safe_next(request))


@login_required
def categories(request):
    form = CategoryForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category created.")
        return redirect("categories")
    cats = Category.objects.filter(user=request.user).annotate(task_count=Count("tasks"))
    return render(request, "tasks/categories.html", {"form": form, "categories": cats, "active": "categories"})


@login_required
@require_POST
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    category.delete()
    messages.success(request, "Category deleted. Its tasks are now uncategorized.")
    return redirect("categories")