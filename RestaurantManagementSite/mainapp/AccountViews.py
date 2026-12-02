from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST


# Redirect users based on their account permissions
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

    if request.method == "POST":
        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():
            login(request, form.get_user())
            return account_redirect(request)

    else:
        form = AuthenticationForm(request)

    return render(
        request,
        "login.html",
        {"form": form}
    )


# Customer registration
def register_view(request):
    if request.user.is_authenticated:
        return account_redirect(request)

    if request.method == "POST":
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)
            user.is_staff = False
            user.is_superuser = False
            user.save()

            login(request, user)

            return redirect("customer_dashboard")

    else:
        form = UserCreationForm()

    return render(
        request,
        "register.html",
        {"form": form}
    )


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

    return render(
        request,
        "customer_dashboard.html"
    )


# Administrator dashboard
@login_required(login_url="login")
def admin_dashboard(request):
    if not request.user.is_staff:
        raise PermissionDenied

    return render(
        request,
        "admin_dashboard.html"
    )
