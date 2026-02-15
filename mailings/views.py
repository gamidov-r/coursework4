from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.cache import cache
from django.core.mail import send_mail
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from users.models import User

from .forms import ClientForm, MailingForm, MailingManagerForm, MessageForm
from .models import Attempt, Client, Mailing, Message


def index(request):
    """Home page view"""
    total_mailings = Mailing.objects.count()
    active_mailings = Mailing.objects.filter(
        status="started", start_time__lte=timezone.now(), end_time__gte=timezone.now()
    ).count()
    unique_clients = Client.objects.values("email").distinct().count()

    # Get random blog posts if blog app exists
    random_posts = []
    if "blog" in settings.INSTALLED_APPS:
        from blog.models import Post

        random_posts = list(Post.objects.filter(is_published=True).order_by("?")[:3])

    context = {
        "total_mailings": total_mailings,
        "active_mailings": active_mailings,
        "unique_clients": unique_clients,
        "random_posts": random_posts,
    }
    return render(request, "index.html", context)


class OwnerRequiredMixin:
    """Mixin to check if user is owner or has special permissions"""

    def test_func(self):
        obj = self.get_object()
        if self.request.user.is_staff:
            return True
        if hasattr(obj, "owner"):
            return obj.owner == self.request.user
        return False


class MailingListView(LoginRequiredMixin, ListView):
    model = Mailing
    template_name = "mailings/mailing_list.html"
    context_object_name = "mailings"
    paginate_by = 10

    def get_queryset(self):
        if self.request.user.is_staff:
            return Mailing.objects.all().select_related("message", "owner").prefetch_related("recipients")
        return Mailing.objects.filter(owner=self.request.user).select_related("message").prefetch_related("recipients")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        for mailing in context["mailings"]:
            mailing.current_status = mailing.update_status()
        return context


class MailingDetailView(LoginRequiredMixin, DetailView):
    model = Mailing
    template_name = "mailings/mailing_detail.html"
    context_object_name = "mailing"

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        obj.update_status()
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["attempts"] = self.object.attempts.all()[:10]
        return context


class MailingCreateView(LoginRequiredMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy("mailings:mailing_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "Рассылка успешно создана")
        return response


class MailingUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = "mailings/mailing_form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def test_func(self):
        mailing = self.get_object()
        return mailing.owner == self.request.user or self.request.user.is_staff

    def get_success_url(self):
        return reverse("mailings:mailing_detail", kwargs={"pk": self.object.pk})


class MailingDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Mailing
    template_name = "mailings/mailing_confirm_delete.html"
    success_url = reverse_lazy("mailings:mailing_list")

    def test_func(self):
        mailing = self.get_object()
        return mailing.owner == self.request.user or self.request.user.is_staff


@login_required
def mailing_send(request, pk):
    """Manual mailing send"""
    mailing = get_object_or_404(Mailing, pk=pk)

    if not (mailing.owner == request.user or request.user.is_staff):
        messages.error(request, "У вас нет прав для отправки этой рассылки")
        return redirect("mailings:mailing_list")

    mailing.update_status()

    if mailing.status != "started":
        messages.error(request, "Рассылка не может быть отправлена в текущем статусе")
        return redirect("mailings:mailing_detail", pk=pk)

    if not mailing.is_active:
        messages.error(request, "Рассылка отключена менеджером")
        return redirect("mailings:mailing_detail", pk=pk)

    recipients = mailing.recipients.all()
    success_count = 0

    for recipient in recipients:
        try:
            send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[recipient.email],
                fail_silently=False,
            )
            Attempt.objects.create(status="success", server_response="Письмо успешно отправлено", mailing=mailing)
            success_count += 1
        except Exception as e:
            Attempt.objects.create(status="failed", server_response=str(e), mailing=mailing)

    messages.success(request, f"Рассылка выполнена. Успешно отправлено: {success_count} из {recipients.count()}")
    return redirect("mailings:mailing_detail", pk=pk)


class ClientListView(LoginRequiredMixin, ListView):
    model = Client
    template_name = "mailings/client_list.html"
    context_object_name = "clients"
    paginate_by = 10

    def get_queryset(self):
        if self.request.user.is_staff:
            return Client.objects.all()
        return Client.objects.filter(owner=self.request.user)


class ClientCreateView(LoginRequiredMixin, CreateView):
    model = Client
    form_class = ClientForm
    template_name = "mailings/client_form.html"
    success_url = reverse_lazy("mailings:client_list")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "Получатель успешно добавлен")
        return response


class ClientUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = "mailings/client_form.html"
    success_url = reverse_lazy("mailings:client_list")

    def test_func(self):
        client = self.get_object()
        return client.owner == self.request.user or self.request.user.is_staff


class ClientDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Client
    template_name = "mailings/client_confirm_delete.html"
    success_url = reverse_lazy("mailings:client_list")

    def test_func(self):
        client = self.get_object()
        return client.owner == self.request.user or self.request.user.is_staff


class MessageListView(LoginRequiredMixin, ListView):
    model = Message
    template_name = "mailings/message_list.html"
    context_object_name = "messages"
    paginate_by = 10

    def get_queryset(self):
        if self.request.user.is_staff:
            return Message.objects.all()
        return Message.objects.filter(owner=self.request.user)


class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = "mailings/message_form.html"
    success_url = reverse_lazy("mailings:message_list")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "Сообщение успешно создано")
        return response


class MessageUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = "mailings/message_form.html"
    success_url = reverse_lazy("mailings:message_list")

    def test_func(self):
        message = self.get_object()
        return message.owner == self.request.user or self.request.user.is_staff


class MessageDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Message
    template_name = "mailings/message_confirm_delete.html"
    success_url = reverse_lazy("mailings:message_list")

    def test_func(self):
        message = self.get_object()
        return message.owner == self.request.user or self.request.user.is_staff


class AttemptListView(LoginRequiredMixin, ListView):
    model = Attempt
    template_name = "mailings/attempt_list.html"
    context_object_name = "attempts"
    paginate_by = 20

    def get_queryset(self):
        if self.request.user.is_staff:
            return Attempt.objects.all().select_related("mailing")
        return Attempt.objects.filter(mailing__owner=self.request.user).select_related("mailing")


class StatisticsView(LoginRequiredMixin, ListView):
    """User statistics view"""

    model = Mailing
    template_name = "mailings/statistics.html"
    context_object_name = "mailings"

    def get_queryset(self):
        if self.request.user.is_staff:
            return Mailing.objects.all().prefetch_related("attempts")
        return Mailing.objects.filter(owner=self.request.user).prefetch_related("attempts")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Calculate statistics
        stats = []
        for mailing in context["mailings"]:
            attempts = mailing.attempts.all()
            total_attempts = attempts.count()
            success_attempts = attempts.filter(status="success").count()
            failed_attempts = attempts.filter(status="failed").count()

            stats.append(
                {
                    "mailing": mailing,
                    "total_attempts": total_attempts,
                    "success_attempts": success_attempts,
                    "failed_attempts": failed_attempts,
                    "success_rate": (success_attempts / total_attempts * 100) if total_attempts > 0 else 0,
                }
            )

        context["statistics"] = stats
        return context
