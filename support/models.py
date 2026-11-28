from django.db import models
from django.contrib.auth.models  import User
# Create your models here.
# creating the user model 

class UserProfile (models.Model):
    user = models.OneToOneField(User, related_name="profile",         on_delete=models.CASCADE,)
    role = models.CharField(max_length=100, choices=(("admin", "Admin"), ("agent", "Agent")), default="agent")
    
# subject and desc - subject is the ticets title
class Subject(models.Model):
    name = models.ForeignKey(User, on_delete=models.CASCADE)
    def __str__(self):
        return self.name
    
# status of the ticket
class Status(models.Model):
    name = models.CharField(max_length=50)
    def __str__(self):
        return self.name
    
# created and last updated time stamps and date
class Ticket(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    description = models.TextField()
    status = models.ForeignKey(Status, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.subject.name

# customer/requester - link from each ticket to the poller who submitted it
class Customer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    tickets = models.OneToOneField(Ticket, related_name="customers")

    def __str__(self):
        return self.user.username
    
# assigned agent link from a ticket to the agent working on it
class AssignedTicket(models.Model):
    ticket = models.OneToOneField(Ticket, on_delete=models.CASCADE)
    agent = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name="assigned_tickets")

    def __str__(self):
        return f"{self.ticket.subject.name} assigned to {self.agent.username}"

# replies: a seperate message/reply record linked to a ticket with its issue not the whole conversation
class Reply(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="replies")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Reply by {self.user.username} on {self.ticket.subject.name}"

# defined status behaviour - ensureing onloy pending, open and solved are valid statuses and decide how new tickets start, with a seperate status table, unassigned ticket should be new - assigned should be open - awaiting response should be pending - nothing to do should be solved
class StatusManager(models.Manager):
    def create_default_statuses(self):
        Status.objects.get_or_create(name="New")
        Status.objects.get_or_create(name="Open")
        Status.objects.get_or_create(name="Pending")
        Status.objects.get_or_create(name="Solved")
        
        if AssignedTicket is not True:
            Status.objects.get_or_create(name="New")
        if AssignedTicket is True:
            Status.objects.get_or_create(name="Open")
        if Reply is True:
            Status.objects.get_or_create(name="Pending")
        else:
            Status.objects.get_or_create(name="Solved")