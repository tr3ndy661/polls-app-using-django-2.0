from django.urls import path
from . import views
from .views import MyLoginView
from django.contrib.auth.views import LogoutView

app_name = "polls"
urlpatterns = [
    path("", views.IndexView.as_view(), name="index"),
    path("ask/", views.ask_question, name="ask"),
    path("<int:question_id>/edit/", views.edit_question, name="edit_question"),
    path("<int:question_id>/delete/", views.delete_question, name="delete_question"),
    path("<int:pk>/", views.DetailView.as_view(), name="detail"),
    path("<int:pk>/results/", views.ResultsView.as_view(), name="results"),
    path("<int:question_id>/vote/", views.vote, name="vote"),
    path("register/", views.register, name="register"),
path("login/",MyLoginView.as_view(template_name="polls/login.html"),name="login",),
path("logout/", LogoutView.as_view(next_page="polls:login"), name="logout"),]
