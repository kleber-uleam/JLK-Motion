from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView as DjangoLoginView
from django.contrib.auth.views import LogoutView as DjangoLogoutView
from django.urls import reverse_lazy
from django.views.generic import FormView

from .forms import LoginForm, RegisterForm


class RegisterView(FormView):
    template_name = "accounts/register.html"
    form_class = RegisterForm
    success_url = reverse_lazy("core:home")

    def form_valid(self, form):
        usuario = form.save()
        login(self.request, usuario)
        messages.success(
            self.request, "Cuenta creada. Ya podés comprar en JLK Motion."
        )
        return super().form_valid(form)


class LoginView(DjangoLoginView):
    template_name = "accounts/login.html"
    form_class = LoginForm


class LogoutView(DjangoLogoutView):
    next_page = reverse_lazy("core:home")
