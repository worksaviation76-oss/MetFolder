from django.contrib.auth import views as av
from django.urls import path, reverse_lazy
from . import views

S = "registration/simple.html"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", av.LoginView.as_view(), name="login"),
    path("login/pin/", views.pin_login, name="pin_login"),
    path("logout/", av.LogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("notifications/", views.notifications, name="notifications"),
    path("docs/", views.docs, name="docs"),
    path("password-reset/", av.PasswordResetView.as_view(
        template_name=S, extra_context={"title": "Forgot password", "hint": "We will email you a link that works for 5 minutes."},
        email_template_name="registration/pw_email.txt", success_url=reverse_lazy("password_reset_done")), name="password_reset"),
    path("password-reset/sent/", av.PasswordResetDoneView.as_view(
        template_name=S, extra_context={"title": "Check your email", "hint": "If an account exists, an email was sent."}), name="password_reset_done"),
    path("password-reset/<uidb64>/<token>/", av.PasswordResetConfirmView.as_view(
        template_name=S, extra_context={"title": "Choose a new password"}, success_url=reverse_lazy("password_reset_complete")), name="password_reset_confirm"),
    path("password-reset/complete/", av.PasswordResetCompleteView.as_view(
        template_name=S, extra_context={"title": "Password changed", "hint": "You can now sign in."}), name="password_reset_complete"),
]
