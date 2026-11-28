from django.contrib import admin

from .models import UserProfile, Customer, Status, Ticket, AssignedTicket, Reply
# Register your models here.,

admin.site.register(UserProfile)
admin.site.register(Customer)
admin.site.register(Status)
admin.site.register(Ticket)
admin.site.register(AssignedTicket)
admin.site.register(Reply)

