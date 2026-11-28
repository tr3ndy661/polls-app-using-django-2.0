from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
# Create your models here.
# creating the user model 

STATUS_PENDING = "Pending"
STATUS_OPEN = "Open"
STATUS_SOLVED = "Solved"
STATUS_NAMES = (STATUS_PENDING, STATUS_OPEN, STATUS_SOLVED)
STATUS_CHOICES = tuple((name, name) for name in STATUS_NAMES)


class UserProfile (models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        related_name="profile",
        on_delete=models.CASCADE,
    )
    role = models.CharField(max_length=100, choices=(("admin", "Admin"), ("agent", "Agent")), default="agent")

class StatusManager(models.Manager):
    def create_default_statuses(self):
        return [
            self.get_or_create(name=name)[0]
            for name, _ in Status.NAME_CHOICES
        ]


class Status(models.Model):
    PENDING = STATUS_PENDING
    OPEN = STATUS_OPEN
    SOLVED = STATUS_SOLVED
    NAME_CHOICES = STATUS_CHOICES

    name = models.CharField(max_length=50, choices=NAME_CHOICES, unique=True)

    objects = StatusManager()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(name__in=STATUS_NAMES),
                name="support_status_valid_name",
            ),
        ]

    def __str__(self):
        return self.name


def get_pending_status_id():
    status, _ = Status.objects.get_or_create(name=Status.PENDING)
    return status.pk


# created and last updated time stamps and date
class Ticket(models.Model):
    subject = models.CharField(max_length=200)
    description = models.TextField()
    status = models.ForeignKey(
        Status,
        on_delete=models.PROTECT,
        default=get_pending_status_id,
    )
    customer = models.ForeignKey(
        "Customer",
        on_delete=models.PROTECT,
        related_name="tickets",
        null=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.subject

# customer/requester - link from each ticket to the poller who submitted it
class Customer(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
    )

    def __str__(self):
        return self.user.username
    
# assigned agent link from a ticket to the agent working on it
class AssignedTicket(models.Model):
    ticket = models.OneToOneField(Ticket, on_delete=models.CASCADE)
    agent = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name="assigned_tickets")

    def clean(self):
        super().clean()
        if self.agent_id and self.agent.role != "agent":
            raise ValidationError({"agent": "Only support agents can be assigned tickets."})

    def __str__(self):
        return f"{self.ticket.subject} assigned to {self.agent.user.username}"

# replies: a seperate message/reply record linked to a ticket with its issue not the whole conversation
class Reply(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="replies")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Reply by {self.user.username} on {self.ticket.subject}"
