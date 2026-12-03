from functools import wraps

from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse

from .models import User


def responsable_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            login_url = reverse("web-login")
            return redirect(f"{login_url}?next={request.path}")
        if request.user.role != User.Role.RESPONSABLE:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return _wrapped
