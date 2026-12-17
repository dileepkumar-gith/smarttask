from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("tasks/", views.task_list, name="task_list"),
    path("tasks/today/", views.task_today, name="task_today"),
    path("tasks/upcoming/", views.task_upcoming, name="task_upcoming"),
    path("tasks/completed/", views.task_completed, name="task_completed"),
    path("tasks/new/", views.task_create, name="task_create"),
    path("tasks/quick-add/", views.task_quick_add, name="task_quick_add"),
    path("tasks/<int:pk>/", views.task_detail, name="task_detail"),
    path("tasks/<int:pk>/edit/", views.task_update, name="task_update"),
    path("tasks/<int:pk>/delete/", views.task_delete, name="task_delete"),
    path("tasks/<int:pk>/toggle/", views.task_toggle, name="task_toggle"),
    path("categories/", views.categories, name="categories"),
    path("categories/<int:pk>/delete/", views.category_delete, name="category_delete"),
]