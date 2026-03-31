from django.urls import path

from . import views

app_name = "edizz"

urlpatterns = [
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/setup/", views.profile_setup, name="profile_setup"),
    path("search/", views.skill_search, name="skill_search"),
    path("pay/", views.pay_to_connect, name="pay_to_connect"),
    path("chat/<int:connection_id>/", views.chat, name="chat"),
    path("chat/<int:connection_id>/refund/", views.request_refund, name="request_refund"),
]
