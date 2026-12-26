from django.urls import path, include
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("pcg/<int:id>", views.content, name="content"),
    path("deals", views.deals, name="deals")
]

