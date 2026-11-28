from django import forms

from .models import Reply, Status, Ticket


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ("subject", "description")


class ReplyForm(forms.ModelForm):
    class Meta:
        model = Reply
        fields = ("message",)
        widgets = {
            "message": forms.Textarea(attrs={"rows": 4}),
        }


class AgentStatusForm(forms.Form):
    status = forms.ChoiceField(choices=Status.NAME_CHOICES)
