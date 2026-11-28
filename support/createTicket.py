from django import forms
from .models import Ticket


# ticket form "subject and description"
class NewTicket (forms.ModelForm):
    subject = forms.CharField (label='Subject')
    description = forms.CharField (label='Description', widget=forms.Textarea)
    
    class Meta:
        model = Ticket
        fields = ('subject', 'description')
    