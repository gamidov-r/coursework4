from django.urls import path

from . import views

app_name = "mailings"

urlpatterns = [
    # Mailing URLs
    path("", views.MailingListView.as_view(), name="mailing_list"),
    path("<int:pk>/", views.MailingDetailView.as_view(), name="mailing_detail"),
    path("create/", views.MailingCreateView.as_view(), name="mailing_create"),
    path("<int:pk>/update/", views.MailingUpdateView.as_view(), name="mailing_update"),
    path("<int:pk>/delete/", views.MailingDeleteView.as_view(), name="mailing_delete"),
    path("<int:pk>/send/", views.mailing_send, name="mailing_send"),
    # Client URLs
    path("clients/", views.ClientListView.as_view(), name="client_list"),
    path("clients/create/", views.ClientCreateView.as_view(), name="client_create"),
    path("clients/<int:pk>/update/", views.ClientUpdateView.as_view(), name="client_update"),
    path("clients/<int:pk>/delete/", views.ClientDeleteView.as_view(), name="client_delete"),
    # Message URLs
    path("messages/", views.MessageListView.as_view(), name="message_list"),
    path("messages/create/", views.MessageCreateView.as_view(), name="message_create"),
    path("messages/<int:pk>/update/", views.MessageUpdateView.as_view(), name="message_update"),
    path("messages/<int:pk>/delete/", views.MessageDeleteView.as_view(), name="message_delete"),
    # Attempt URLs
    path("attempts/", views.AttemptListView.as_view(), name="attempt_list"),
    # Statistics
    path("statistics/", views.StatisticsView.as_view(), name="statistics"),
]
