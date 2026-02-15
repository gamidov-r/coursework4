from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from .forms import UserProfileForm, UserRegisterForm
from .models import User


class UserLoginView(LoginView):
    template_name = "users/login.html"

    def get_success_url(self):
        return reverse_lazy("index")


class UserLogoutView(LogoutView):
    next_page = "index"


class UserRegisterView(CreateView):
    model = User
    form_class = UserRegisterForm
    template_name = "users/register.html"
    success_url = reverse_lazy("users:login")

    def form_valid(self, form):
        response = super().form_valid(form)

        # Send welcome email
        try:
            send_mail(
                subject="Добро пожаловать в сервис рассылок",
                message=f"Здравствуйте, {self.object.email}!\n\nВы успешно зарегистрировались в нашем сервисе.",
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[self.object.email],
                fail_silently=True,
            )
        except:
            pass

        messages.success(self.request, "Регистрация прошла успешно! Теперь вы можете войти.")
        return response


class ProfileView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserProfileForm
    template_name = "users/profile.html"

    def get_object(self, queryset=None):
        return self.request.user

    def get_success_url(self):
        return reverse("users:profile")

    def form_valid(self, form):
        messages.success(self.request, "Профиль успешно обновлен")
        return super().form_valid(form)


class UserListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    """View for managers to see all users"""

    model = User
    template_name = "users/user_list.html"
    context_object_name = "users"
    paginate_by = 20

    def test_func(self):
        return self.request.user.is_staff

    def handle_no_permission(self):
        messages.error(self.request, "У вас нет прав для просмотра этой страницы")
        return redirect("index")


@login_required
def toggle_user_active(request, pk):
    """Toggle user active status (for managers)"""
    if not request.user.is_staff:
        messages.error(request, "У вас нет прав для выполнения этого действия")
        return redirect("index")

    user = get_object_or_404(User, pk=pk)
    if user != request.user:  # Prevent deactivating yourself
        user.is_active = not user.is_active
        user.save()
        status = "активирован" if user.is_active else "заблокирован"
        messages.success(request, f"Пользователь {user.email} успешно {status}")
    else:
        messages.error(request, "Вы не можете заблокировать самого себя")

    return redirect("users:user_list")
