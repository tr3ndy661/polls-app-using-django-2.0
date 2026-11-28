from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from django.urls import reverse

from .models import AssignedTicket, Customer, Reply, Status, Ticket, UserProfile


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


class TicketViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="poller")

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("support:new_ticket"))

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    def test_customer_can_submit_ticket_with_pending_status(self):
        another_user = get_user_model().objects.create_user(username="other")
        another_customer = Customer.objects.create(user=another_user)
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("support:new_ticket"),
            {
                "subject": "Login issue",
                "description": "I can't sign in.",
                "customer": another_customer.pk,
                "status": "Solved",
            },
        )

        ticket = Ticket.objects.get(subject="Login issue")
        self.assertRedirects(
            response,
            reverse("support:ticket_detail", args=(ticket.pk,)),
        )
        self.assertEqual(ticket.customer.user, self.user)
        self.assertEqual(ticket.status.name, Status.PENDING)

    def test_invalid_ticket_is_not_created(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("support:new_ticket"),
            {"subject": "", "description": "Missing a subject."},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Ticket.objects.exists())
        self.assertContains(response, "This field is required.")

    def test_customer_can_only_view_their_own_ticket(self):
        customer = Customer.objects.create(user=self.user)
        ticket = Ticket.objects.create(
            customer=customer,
            subject="Login issue",
            description="I can't sign in.",
        )
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("support:ticket_detail", args=(ticket.pk,))
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, ticket.subject)
        self.assertContains(response, "support-status--pending")

        another_user = get_user_model().objects.create_user(username="other")
        self.client.force_login(another_user)
        response = self.client.get(
            reverse("support:ticket_detail", args=(ticket.pk,))
        )

        self.assertEqual(response.status_code, 404)


class MyTicketsViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="poller")
        self.client.force_login(self.user)

    def test_empty_state_is_shown_when_customer_has_no_tickets(self):
        response = self.client.get(reverse("support:my_tickets"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nothing to show yet.")

    def test_list_only_shows_current_customers_tickets(self):
        customer = Customer.objects.create(user=self.user)
        own_ticket = Ticket.objects.create(
            customer=customer,
            subject="My ticket",
            description="My issue.",
        )
        other_user = get_user_model().objects.create_user(username="other")
        other_customer = Customer.objects.create(user=other_user)
        other_ticket = Ticket.objects.create(
            customer=other_customer,
            subject="Other ticket",
            description="Someone else's issue.",
        )

        response = self.client.get(reverse("support:my_tickets"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, own_ticket.subject)
        self.assertContains(response, "support-status--pending")
        self.assertNotContains(response, other_ticket.subject)

    def test_anonymous_user_is_redirected_to_login(self):
        self.client.logout()

        response = self.client.get(reverse("support:my_tickets"))

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)


class CustomerReplyTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="poller")
        self.customer = Customer.objects.create(user=self.user)
        solved, _ = Status.objects.get_or_create(name=Status.SOLVED)
        self.ticket = Ticket.objects.create(
            customer=self.customer,
            subject="Login issue",
            description="I can't sign in.",
            status=solved,
        )
        self.client.force_login(self.user)

    def test_customer_reply_reopens_solved_ticket(self):
        response = self.client.post(
            reverse("support:ticket_detail", args=(self.ticket.pk,)),
            {"message": "I still need help."},
        )

        self.assertRedirects(
            response,
            reverse("support:ticket_detail", args=(self.ticket.pk,)),
        )
        self.ticket.refresh_from_db()
        reply = self.ticket.replies.get()
        self.assertEqual(reply.user, self.user)
        self.assertEqual(reply.message, "I still need help.")
        self.assertEqual(self.ticket.status.name, Status.OPEN)

    def test_customer_cannot_reply_to_another_customers_ticket(self):
        other_user = get_user_model().objects.create_user(username="other")
        self.client.force_login(other_user)

        response = self.client.post(
            reverse("support:ticket_detail", args=(self.ticket.pk,)),
            {"message": "Unauthorized reply."},
        )

        self.assertEqual(response.status_code, 404)
        self.assertFalse(self.ticket.replies.exists())


class AgentWorkflowTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.agent_user = user_model.objects.create_user(
            username="agent",
            password="test-pass-123",
        )
        self.agent_profile = UserProfile.objects.create(
            user=self.agent_user,
            role="agent",
        )
        customer_user = user_model.objects.create_user(username="poller")
        customer = Customer.objects.create(user=customer_user)
        self.ticket = Ticket.objects.create(
            customer=customer,
            subject="Login issue",
            description="I can't sign in.",
        )
        AssignedTicket.objects.create(
            ticket=self.ticket,
            agent=self.agent_profile,
        )

    def test_agent_dashboard_shows_only_assigned_tickets(self):
        other_agent_user = get_user_model().objects.create_user(username="other-agent")
        other_agent = UserProfile.objects.create(
            user=other_agent_user,
            role="agent",
        )
        other_customer_user = get_user_model().objects.create_user(username="other-poller")
        other_customer = Customer.objects.create(user=other_customer_user)
        other_ticket = Ticket.objects.create(
            customer=other_customer,
            subject="Other issue",
            description="Another issue.",
        )
        AssignedTicket.objects.create(ticket=other_ticket, agent=other_agent)
        self.client.force_login(self.agent_user)

        response = self.client.get(reverse("support:agent_dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.ticket.subject)
        self.assertNotContains(response, other_ticket.subject)

    def test_non_agent_cannot_access_agent_dashboard(self):
        customer_user = get_user_model().objects.create_user(username="regular-user")
        self.client.force_login(customer_user)

        response = self.client.get(reverse("support:agent_dashboard"))

        self.assertEqual(response.status_code, 403)

    def test_agent_can_reply_and_update_status_only_on_assigned_ticket(self):
        self.client.force_login(self.agent_user)

        reply_response = self.client.post(
            reverse("support:agent_reply", args=(self.ticket.pk,)),
            {"message": "Please try resetting your password."},
        )
        self.ticket.refresh_from_db()
        self.assertRedirects(
            reply_response,
            reverse("support:agent_ticket_detail", args=(self.ticket.pk,)),
        )
        self.assertEqual(self.ticket.replies.get().user, self.agent_user)
        self.assertEqual(self.ticket.status.name, Status.PENDING)

        status_response = self.client.post(
            reverse("support:agent_update_status", args=(self.ticket.pk,)),
            {"status": Status.SOLVED},
        )
        self.ticket.refresh_from_db()
        self.assertRedirects(
            status_response,
            reverse("support:agent_ticket_detail", args=(self.ticket.pk,)),
        )
        self.assertEqual(self.ticket.status.name, Status.SOLVED)

    def test_removing_agent_preserves_ticket_and_reply_history(self):
        Reply.objects.create(
            ticket=self.ticket,
            user=self.agent_user,
            message="Work in progress.",
        )

        self.agent_user.delete()

        self.ticket.refresh_from_db()
        self.assertTrue(Ticket.objects.filter(pk=self.ticket.pk).exists())
        self.assertEqual(self.ticket.replies.get().user, None)
        self.assertFalse(AssignedTicket.objects.filter(ticket=self.ticket).exists())

    def test_agent_login_redirects_to_agent_dashboard(self):
        response = self.client.post(
            reverse("polls:login"),
            {"username": "agent", "password": "test-pass-123"},
        )

        self.assertRedirects(response, reverse("support:agent_dashboard"))

    def test_customer_login_still_redirects_to_polls(self):
        customer_user = get_user_model().objects.create_user(
            username="regular-poller",
            password="test-pass-123",
        )

        response = self.client.post(
            reverse("polls:login"),
            {"username": customer_user.username, "password": "test-pass-123"},
        )

        self.assertRedirects(response, reverse("polls:index"))

    def test_agent_can_only_open_assigned_tickets(self):
        another_agent_user = get_user_model().objects.create_user(username="other-agent")
        another_agent = UserProfile.objects.create(
            user=another_agent_user,
            role="agent",
        )
        customer_user = get_user_model().objects.create_user(username="other-poller")
        customer = Customer.objects.create(user=customer_user)
        ticket = Ticket.objects.create(
            customer=customer,
            subject="Other issue",
            description="Not assigned to this agent.",
        )
        AssignedTicket.objects.create(ticket=ticket, agent=another_agent)
        self.client.force_login(self.agent_user)

        response = self.client.get(
            reverse("support:agent_ticket_detail", args=(ticket.pk,))
        )

        self.assertEqual(response.status_code, 404)

    def test_admin_cannot_assign_a_non_agent_profile(self):
        admin_user = get_user_model().objects.create_user(username="support-admin")
        admin_profile = UserProfile.objects.create(user=admin_user, role="admin")
        assignment = AssignedTicket(
            ticket=self.ticket,
            agent=admin_profile,
        )

        with self.assertRaises(ValidationError):
            assignment.full_clean()
