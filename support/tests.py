from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Customer, Status, Ticket


class StatusModelTests(TestCase):
    def test_create_default_statuses_creates_only_supported_statuses(self):
        Status.objects.create_default_statuses()

        self.assertSetEqual(
            set(Status.objects.values_list("name", flat=True)),
            {Status.PENDING, Status.OPEN, Status.SOLVED},
        )

    def test_new_ticket_defaults_to_pending(self):
        user = get_user_model().objects.create_user(username="poller")
        customer = Customer.objects.create(user=user)

        ticket = Ticket.objects.create(
            subject="Login issue",
            description="I can't sign in.",
            customer=customer,
        )

        self.assertEqual(ticket.status.name, Status.PENDING)

    def test_status_table_rejects_unsupported_statuses(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Status.objects.create(name="New")
