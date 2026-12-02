
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST

from .decorators import staff_required


# Redirect users based on their role
def account_redirect(request):
    if not request.user.is_authenticated:
        return redirect("login")

    if request.user.is_staff:
        return redirect("admin_dashboard")

    return redirect("customer_dashboard")


# Login
def login_view(request):
    if request.user.is_authenticated:
        return account_redirect(request)

    form = AuthenticationForm(request, data=request.POST if request.method == "POST" else None)

    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return account_redirect(request)

    return render(request, "login.html", {"form": form})


# Customer registration
def register_view(request):
    if request.user.is_authenticated:
        return account_redirect(request)

    form = UserCreationForm(request.POST if request.method == "POST" else None)

    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.is_staff = False
        user.is_superuser = False
        user.save()

        login(request, user)
        return redirect("customer_dashboard")

    return render(request, "register.html", {"form": form})


# Logout
@require_POST
def logout_view(request):
    logout(request)
    return redirect("home")


# Customer dashboard
@login_required(login_url="login")
def customer_dashboard(request):
    if request.user.is_staff:
        return redirect("admin_dashboard")

    return render(request, "customer_dashboard.html")


# Administrator dashboard
@staff_required
def admin_dashboard(request):
    return render(request, "admin_dashboard.html")
