from django.contrib import admin

from .models import AssignedTicket, Customer, Reply, Status, Ticket, UserProfile
# Register your models here.,

admin.site.register(UserProfile)
admin.site.register(Customer)
admin.site.register(Status)
admin.site.register(Ticket)
@admin.register(AssignedTicket)
class AssignedTicketAdmin(admin.ModelAdmin):
    list_display = ("ticket", "agent")

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "agent":
            kwargs["queryset"] = UserProfile.objects.filter(role="agent")
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


admin.site.register(Reply)

