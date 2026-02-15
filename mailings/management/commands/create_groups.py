from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand

from mailings.models import Client, Mailing, Message
from users.models import User


class Command(BaseCommand):
    help = "Create groups and assign permissions"

    def handle(self, *args, **options):
        # Create Managers group
        managers_group, created = Group.objects.get_or_create(name="Менеджеры")

        if created:
            self.stdout.write(self.style.SUCCESS('Group "Менеджеры" created'))
        else:
            self.stdout.write(self.style.WARNING('Group "Менеджеры" already exists'))

        # Clear existing permissions
        managers_group.permissions.clear()

        # Get permissions for managers
        # User permissions
        user_ct = ContentType.objects.get_for_model(User)
        view_user_perm = Permission.objects.get(codename="view_user", content_type=user_ct)
        can_view_all_users = Permission.objects.get(codename="can_view_all_users", content_type=user_ct)
        can_block_user = Permission.objects.get(codename="can_block_user", content_type=user_ct)

        # Mailing permissions
        mailing_ct = ContentType.objects.get_for_model(Mailing)
        view_mailing_perm = Permission.objects.get(codename="view_mailing", content_type=mailing_ct)
        can_view_all_mailings = Permission.objects.get(codename="can_view_all_mailings", content_type=mailing_ct)
        can_disable_mailing = Permission.objects.get(codename="can_disable_mailing", content_type=mailing_ct)

        # Client permissions
        client_ct = ContentType.objects.get_for_model(Client)
        view_client_perm = Permission.objects.get(codename="view_client", content_type=client_ct)
        can_view_clients = Permission.objects.get(codename="can_view_clients", content_type=client_ct)

        # Message permissions
        message_ct = ContentType.objects.get_for_model(Message)
        view_message_perm = Permission.objects.get(codename="view_message", content_type=message_ct)
        can_view_messages = Permission.objects.get(codename="can_view_messages", content_type=message_ct)

        # Assign permissions to managers
        permissions = [
            view_user_perm,
            can_view_all_users,
            can_block_user,
            view_mailing_perm,
            can_view_all_mailings,
            can_disable_mailing,
            view_client_perm,
            can_view_clients,
            view_message_perm,
            can_view_messages,
        ]

        managers_group.permissions.add(*permissions)

        self.stdout.write(self.style.SUCCESS(f'Added {len(permissions)} permissions to "Менеджеры" group'))
