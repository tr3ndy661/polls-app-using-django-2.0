from django.contrib import admin
from django.urls import include, path
from django.shortcuts import redirect

urlpatterns = [
    path("", lambda request: redirect("polls/"), name="root"),
    path("polls/", include("polls.urls")),
    path("support/", include("support.urls")),
    path("admin/", admin.site.urls),
]