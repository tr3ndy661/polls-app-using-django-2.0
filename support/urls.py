from django.urls import path

from . import views

app_name = "support"

urlpatterns = [
    path("tickets/new/", views.new_ticket, name="new_ticket"),
    path("tickets/", views.my_tickets, name="my_tickets"),
    path("tickets/<int:ticket_id>/", views.ticket_detail, name="ticket_detail"),
    path("agent/", views.agent_dashboard, name="agent_dashboard"),
    path(
        "agent/tickets/<int:ticket_id>/",
        views.agent_ticket_detail,
        name="agent_ticket_detail",
    ),
    path(
        "agent/tickets/<int:ticket_id>/reply/",
        views.agent_reply,
        name="agent_reply",
    ),
    path(
        "agent/tickets/<int:ticket_id>/status/",
        views.agent_update_status,
        name="agent_update_status",
    ),
]
