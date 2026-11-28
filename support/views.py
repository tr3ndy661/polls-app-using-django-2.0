from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .forms import AgentStatusForm, ReplyForm, TicketForm
from .models import AssignedTicket, Customer, Status, Ticket, UserProfile


def _update_ticket_status(ticket, status_name):
    status, _ = Status.objects.get_or_create(name=status_name)
    ticket.status = status
    ticket.save(update_fields=("status", "updated_at"))


def _get_agent_profile(user):
    profile = UserProfile.objects.filter(user=user, role="agent").first()
    if profile is None:
        raise PermissionDenied
    return profile


def _get_assigned_ticket(ticket_id, agent_profile):
    return get_object_or_404(
        Ticket.objects.select_related("status", "customer__user"),
        pk=ticket_id,
        assignedticket__agent=agent_profile,
    )


def _render_agent_ticket(request, ticket, reply_form=None, status_form=None):
    replies = ticket.replies.select_related("user").order_by("created_at", "pk")
    return render(
        request,
        "support/agent_ticket_detail.html",
        {
            "ticket": ticket,
            "replies": replies,
            "reply_form": reply_form or ReplyForm(),
            "status_form": status_form or AgentStatusForm(
                initial={"status": ticket.status.name}
            ),
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def new_ticket(request):
    if request.method == "POST":
        form = TicketForm(request.POST)
        if form.is_valid():
            customer, _ = Customer.objects.get_or_create(user=request.user)
            ticket = form.save(commit=False)
            ticket.customer = customer
            ticket.save()
            messages.success(request, "Your support ticket was submitted.")
            return redirect("support:ticket_detail", ticket_id=ticket.pk)
    else:
        form = TicketForm()

    return render(request, "support/new_ticket.html", {"form": form})


@login_required
@require_http_methods(["GET"])
def my_tickets(request):
    tickets = (
        Ticket.objects.filter(customer__user=request.user)
        .select_related("status")
        .order_by("-updated_at", "-pk")
    )
    return render(request, "support/my_tickets.html", {"tickets": tickets})


@login_required
@require_http_methods(["GET", "POST"])
def ticket_detail(request, ticket_id):
    ticket = get_object_or_404(
        Ticket.objects.select_related("status"),
        pk=ticket_id,
        customer__user=request.user,
    )
    reply_form = ReplyForm(request.POST or None)
    if request.method == "POST" and reply_form.is_valid():
        with transaction.atomic():
            reply = reply_form.save(commit=False)
            reply.ticket = ticket
            reply.user = request.user
            reply.save()
            _update_ticket_status(ticket, Status.OPEN)
        messages.success(request, "Your reply was sent.")
        return redirect("support:ticket_detail", ticket_id=ticket.pk)

    replies = ticket.replies.select_related("user").order_by("created_at", "pk")
    return render(
        request,
        "support/ticket_detail.html",
        {"ticket": ticket, "replies": replies, "reply_form": reply_form},
    )


@login_required
@require_http_methods(["GET"])
def agent_dashboard(request):
    agent_profile = _get_agent_profile(request.user)
    assignments = (
        AssignedTicket.objects.filter(agent=agent_profile)
        .select_related("ticket", "ticket__status", "ticket__customer__user")
        .order_by("-ticket__updated_at", "-ticket_id")
    )
    return render(
        request,
        "support/agent_dashboard.html",
        {"assignments": assignments},
    )


@login_required
@require_http_methods(["GET"])
def agent_ticket_detail(request, ticket_id):
    agent_profile = _get_agent_profile(request.user)
    ticket = _get_assigned_ticket(ticket_id, agent_profile)
    return _render_agent_ticket(request, ticket)


@login_required
@require_POST
def agent_reply(request, ticket_id):
    agent_profile = _get_agent_profile(request.user)
    ticket = _get_assigned_ticket(ticket_id, agent_profile)
    form = ReplyForm(request.POST)
    if form.is_valid():
        with transaction.atomic():
            reply = form.save(commit=False)
            reply.ticket = ticket
            reply.user = request.user
            reply.save()
            _update_ticket_status(ticket, Status.PENDING)
        messages.success(request, "Your reply was sent.")
        return redirect("support:agent_ticket_detail", ticket_id=ticket.pk)

    return _render_agent_ticket(request, ticket, reply_form=form)


@login_required
@require_POST
def agent_update_status(request, ticket_id):
    agent_profile = _get_agent_profile(request.user)
    ticket = _get_assigned_ticket(ticket_id, agent_profile)
    form = AgentStatusForm(request.POST)
    if form.is_valid():
        _update_ticket_status(ticket, form.cleaned_data["status"])
        messages.success(request, "Ticket status updated.")
        return redirect("support:agent_ticket_detail", ticket_id=ticket.pk)

    return _render_agent_ticket(request, ticket, status_form=form)
