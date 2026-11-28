from django.db import models
from django.contrib.auth.models  import User
# Create your models here.
# creating the user model 

class UserProfile (models.Model):
    user = models.OneToOneField(User, related_name="profile",         on_delete=models.CASCADE,)
    role = models.CharField(max_length=100, choices=(("admin", "Admin"), ("user", "User")), default="user")
    
    # subject and desc
class Subject(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()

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
    status = models.ForeignKey(Status, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.subject.name