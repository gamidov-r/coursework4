from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.utils import timezone

from mailings.models import Attempt, Mailing


class Command(BaseCommand):
    help = "Send scheduled mailings"

    def add_arguments(self, parser):
        parser.add_argument(
            "--mailing-id",
            type=int,
            help="Send specific mailing by ID",
        )

    def handle(self, *args, **options):
        mailing_id = options.get("mailing_id")

        if mailing_id:
            # Send specific mailing
            try:
                mailing = Mailing.objects.get(pk=mailing_id)
                self.send_mailing(mailing)
            except Mailing.DoesNotExist:
                self.stdout.write(self.style.ERROR(f"Mailing with ID {mailing_id} not found"))
        else:
            # Send all active mailings
            mailings = Mailing.objects.filter(
                status="started", is_active=True, start_time__lte=timezone.now(), end_time__gte=timezone.now()
            )

            if not mailings.exists():
                self.stdout.write(self.style.WARNING("No active mailings to send"))
                return

            for mailing in mailings:
                self.send_mailing(mailing)

    def send_mailing(self, mailing):
        """Send a specific mailing"""
        recipients = mailing.recipients.all()

        if not recipients.exists():
            self.stdout.write(self.style.WARNING(f"Mailing #{mailing.id} has no recipients"))
            return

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
                self.stdout.write(self.style.SUCCESS(f"Sent to {recipient.email}"))
            except Exception as e:
                Attempt.objects.create(status="failed", server_response=str(e), mailing=mailing)
                self.stdout.write(self.style.ERROR(f"Failed to send to {recipient.email}: {e}"))

        self.stdout.write(
            self.style.SUCCESS(f"Mailing #{mailing.id} completed. Sent: {success_count}/{recipients.count()}")
        )
