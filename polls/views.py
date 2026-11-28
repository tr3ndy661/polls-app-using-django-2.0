from django.db.models import F
from django.db import transaction
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.views import generic
from django.shortcuts import render, redirect
from .create_user import UserCreationForm
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods, require_POST
from .models import Choice, Question, Vote
from .Ask import Ask, ChoiceFormSet
from support.models import UserProfile
# from django.contrib.auth.mixins import LoginRequiredMixin


class IndexView(generic.ListView):
    template_name = "polls/index.html"
    context_object_name = "latest_question_list"

    def get_queryset(self):
        """Return the last five published questions (not including those set to be published in the future)."""
        return Question.objects.filter(pub_date__lte=timezone.now()).order_by("-pub_date")[:5]


class DetailView(generic.DetailView):
    model = Question
    template_name = "polls/detail.html"
    
    def get_queryset(self):
        """Excludes any questions that aren't published yet."""
        return Question.objects.filter(pub_date__lte=timezone.now())


class ResultsView(generic.DetailView):
    model = Question
    template_name = "polls/results.html"
    
    def get_queryset(self):
        """Excludes any questions that aren't published yet."""
        return Question.objects.filter(pub_date__lte=timezone.now())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        choices = list(self.object.choice_set.all())
        total_votes = sum(choice.votes for choice in choices)

        for choice in choices:
            choice.vote_percentage = (
                choice.votes * 100 / total_votes if total_votes else 0
            )

        context["choice_results"] = choices
        context["total_votes"] = total_votes
        return context

@login_required
@require_POST
def vote(request, question_id):
    question = get_object_or_404(Question, pk=question_id)
    try:
        selected_choice = question.choice_set.get(pk=request.POST["choice"])
    except (KeyError, Choice.DoesNotExist):
        # Redisplay the question voting form.
        return render(
            request,
            "polls/detail.html",
            {
                "question": question,
                "error_message": "You didn't select a choice.",
            },
        )

    with transaction.atomic():
        _, created = Vote.objects.get_or_create(
            user=request.user,
            question=question,
            defaults={"choice": selected_choice},
        )
        if created:
            Choice.objects.filter(pk=selected_choice.pk).update(
                votes=F("votes") + 1
            )
            return HttpResponseRedirect(reverse("polls:results", args=(question.id,)))

    return render(
        request,
        "polls/detail.html",
        {
            "question": question,
            "error_message": "You have already voted in this poll.",
        },
    )
    
# registeration:
def register(request):
        if request.method == "POST":
            form = UserCreationForm(request.POST)
            if form.is_valid():
                form.save()
                return redirect('polls:index')
        else:
            form = UserCreationForm()
            
        return render(request, "polls/register.html", {"form": form})
    
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy
from django.contrib import messages


class MyLoginView(LoginView):
    redirect_authenticated_user = True
    
    def get_success_url(self):
        redirect_url = self.get_redirect_url()
        if redirect_url:
            return redirect_url
        if UserProfile.objects.filter(
            user=self.request.user,
            role="agent",
        ).exists():
            return reverse_lazy("support:agent_dashboard")
        return reverse_lazy("polls:index")
    
    def form_invalid(self, form):
        messages.error(self.request,'Invalid username or password')
        return self.render_to_response(self.get_context_data(form=form))

@login_required
def ask_question(request):
    if request.method == "POST":
        form = Ask(request.POST)
        choice_formset = ChoiceFormSet(request.POST, instance=form.instance)
        form_is_valid = form.is_valid()
        choice_formset_is_valid = choice_formset.is_valid()
        if form_is_valid and choice_formset_is_valid:
            with transaction.atomic():
                question = form.save(commit=False)
                question.pub_date = timezone.now()
                question.created_by = request.user
                question.save()
                choice_formset.instance = question
                choice_formset.save()
            return redirect("polls:detail", pk=question.pk)
    else:
        form = Ask()
        choice_formset = ChoiceFormSet(instance=form.instance)

    return render(
        request,
        "polls/ask.html",
        {"form": form, "choice_formset": choice_formset},
    )


@login_required
@require_http_methods(["GET", "POST"])
def edit_question(request, question_id):
    question = get_object_or_404(
        Question,
        pk=question_id,
        created_by=request.user,
    )

    if request.method == "POST":
        form = Ask(request.POST, instance=question)
        choice_formset = ChoiceFormSet(request.POST, instance=question)
        form_is_valid = form.is_valid()
        choice_formset_is_valid = choice_formset.is_valid()
        if form_is_valid and choice_formset_is_valid:
            with transaction.atomic():
                form.save()
                choice_formset.save()
            return redirect("polls:detail", pk=question.pk)
    else:
        form = Ask(instance=question)
        choice_formset = ChoiceFormSet(instance=question)

    return render(
        request,
        "polls/edit_question.html",
        {
            "form": form,
            "choice_formset": choice_formset,
            "question": question,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def delete_question(request, question_id):
    question = get_object_or_404(
        Question,
        pk=question_id,
        created_by=request.user,
    )

    if request.method == "POST":
        question.delete()
        return redirect("polls:index")

    return render(
        request,
        "polls/delete_question.html",
        {"question": question},
    )