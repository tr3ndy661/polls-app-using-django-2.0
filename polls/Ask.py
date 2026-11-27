from django import forms
from django.forms import inlineformset_factory

from .models import Choice, Question


class Ask(forms.ModelForm):
    class Meta:
        model = Question
        fields = ("question_text",)


ChoiceFormSet = inlineformset_factory(
    Question,
    Choice,
    fields=("choice_text",),
    extra=0,
    min_num=2,
    max_num=4,
    validate_min=True,
    validate_max=True,
)
    