from django.urls import path

from . import views

urlpatterns = [
    path("branches/", views.BranchListCreateView.as_view(), name="branch-list"),
    path("branches/<int:pk>/", views.BranchUpdateView.as_view(), name="branch-update"),
]
