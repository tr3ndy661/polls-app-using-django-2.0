import datetime

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from django.urls import reverse

from .models import Choice, Question, Vote


class QuestionModelTests(TestCase):
    def test_was_published_recently_with_future_question(self):
        """
        was_published_recently() returns False for questions whose pub_date
        is in the future.
        """
        time = timezone.now() + datetime.timedelta(days=30)
        future_question = Question(pub_date=time)
        self.assertIs(future_question.was_published_recently(), False)

    def test_was_published_recently_with_old_question(self):
        """
        was_published_recently() returns False for questions whose pub_date
        is older than 1 day.
        """
        time = timezone.now() - datetime.timedelta(days=1, seconds=1)
        old_question = Question(pub_date=time)
        self.assertIs(old_question.was_published_recently(), False)

    def test_was_published_recently_with_recent_question(self):
        """
        was_published_recently() returns True for questions whose pub_date
        is within the last day.
        """
        time = timezone.now() - datetime.timedelta(hours=23, minutes=59, seconds=59)
        recent_question = Question(pub_date=time)
        self.assertIs(recent_question.was_published_recently(), True)


def create_question(question_text, days):
    """
    Create a question with the given `question_text` and published the
    given number of `days` offset to now (negative for questions published
    in the past, positive for questions that have yet to be published).
    """
    time = timezone.now() + datetime.timedelta(days=days)
    return Question.objects.create(question_text=question_text, pub_date=time)


class QuestionIndexViewTests(TestCase):
    def test_no_questions(self):
        """
        If no questions exist, an appropriate message is displayed.
        """
        response = self.client.get(reverse("polls:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No polls are available.")
        self.assertQuerysetEqual(response.context["latest_question_list"], [])

    def test_past_question(self):
        """
        Questions with a pub_date in the past are displayed on the
        index page.
        """
        question = create_question(question_text="Past question.", days=-30)
        response = self.client.get(reverse("polls:index"))
        self.assertQuerysetEqual(
            response.context["latest_question_list"],
            [question],
        )

    def test_future_question(self):
        """
        Questions with a pub_date in the future aren't displayed on
        the index page.
        """
        create_question(question_text="Future question.", days=30)
        response = self.client.get(reverse("polls:index"))
        self.assertContains(response, "No polls are available.")
        self.assertQuerysetEqual(response.context["latest_question_list"], [])

    def test_future_question_and_past_question(self):
        """
        Even if both past and future questions exist, only past questions
        are displayed.
        """
        question = create_question(question_text="Past question.", days=-30)
        create_question(question_text="Future question.", days=30)
        response = self.client.get(reverse("polls:index"))
        self.assertQuerysetEqual(
            response.context["latest_question_list"],
            [question],
        )

    def test_two_past_questions(self):
        """
        The questions index page may display multiple questions.
        """
        question1 = create_question(question_text="Past question 1.", days=-30)
        question2 = create_question(question_text="Past question 2.", days=-5)
        response = self.client.get(reverse("polls:index"))
        self.assertQuerysetEqual(
            response.context["latest_question_list"],
            [question2, question1],
        )


class QuestionDetailViewTests(TestCase):
    def test_future_question(self):
        """
        The detail view of a question with a pub_date in the future
        returns a 404 not found.
        """
        future_question = create_question(question_text="Future question.", days=5)
        url = reverse("polls:detail", args=(future_question.id,))
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_past_question(self):
        """
        The detail view of a question with a pub_date in the past
        displays the question's text.
        """
        past_question = create_question(question_text="Past Question.", days=-5)
        url = reverse("polls:detail", args=(past_question.id,))
        response = self.client.get(url)
        self.assertContains(response, past_question.question_text)

    def test_anonymous_user_can_view_question_but_not_vote_form(self):
        question = create_question(question_text="Public question.", days=-1)
        choice = Choice.objects.create(question=question, choice_text="Choice A")

        response = self.client.get(reverse("polls:detail", args=(question.id,)))

        self.assertContains(response, question.question_text)
        self.assertContains(response, choice.choice_text)
        self.assertContains(response, "Log in")
        self.assertNotContains(response, 'name="choice"')

    def test_authenticated_user_sees_vote_form(self):
        user = User.objects.create_user(username="poll_voter", password="test-pass-123")
        question = create_question(question_text="Poll question.", days=-1)
        Choice.objects.create(question=question, choice_text="Choice A")
        self.client.force_login(user)

        response = self.client.get(reverse("polls:detail", args=(question.id,)))

        self.assertContains(response, 'name="choice"')
        self.assertContains(response, 'value="Vote"')

    def test_login_returns_to_question_from_next_parameter(self):
        User.objects.create_user(username="poll_voter", password="test-pass-123")
        question = create_question(question_text="Poll question.", days=-1)
        detail_url = reverse("polls:detail", args=(question.id,))

        response = self.client.post(
            f"{reverse('polls:login')}?next={detail_url}",
            {"username": "poll_voter", "password": "test-pass-123"},
        )

        self.assertRedirects(response, detail_url, fetch_redirect_response=False)


class VoteViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="single_voter",
            password="test-pass-123",
        )
        self.question = create_question(question_text="Favorite season?", days=-1)
        self.first_choice = Choice.objects.create(
            question=self.question,
            choice_text="Spring",
        )
        self.second_choice = Choice.objects.create(
            question=self.question,
            choice_text="Autumn",
        )
        self.client.force_login(self.user)

    def test_user_can_vote_once_per_question(self):
        vote_url = reverse("polls:vote", args=(self.question.pk,))

        first_response = self.client.post(
            vote_url,
            {"choice": self.first_choice.pk},
        )
        second_response = self.client.post(
            vote_url,
            {"choice": self.second_choice.pk},
        )

        self.assertRedirects(
            first_response,
            reverse("polls:results", args=(self.question.pk,)),
        )
        self.assertEqual(second_response.status_code, 200)
        self.assertContains(second_response, "You have already voted in this poll.")
        self.first_choice.refresh_from_db()
        self.second_choice.refresh_from_db()
        self.assertEqual(self.first_choice.votes, 1)
        self.assertEqual(self.second_choice.votes, 0)
        self.assertEqual(Vote.objects.filter(user=self.user, question=self.question).count(), 1)

    def test_invalid_choice_does_not_record_vote(self):
        response = self.client.post(
            reverse("polls:vote", args=(self.question.pk,)),
            {"choice": 99999},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "You didn't select a choice.")
        self.assertFalse(Vote.objects.filter(user=self.user, question=self.question).exists())

    def test_user_can_vote_on_a_different_question(self):
        self.client.post(
            reverse("polls:vote", args=(self.question.pk,)),
            {"choice": self.first_choice.pk},
        )
        another_question = create_question(question_text="Favorite color?", days=-1)
        another_choice = Choice.objects.create(
            question=another_question,
            choice_text="Blue",
        )

        response = self.client.post(
            reverse("polls:vote", args=(another_question.pk,)),
            {"choice": another_choice.pk},
        )

        self.assertRedirects(
            response,
            reverse("polls:results", args=(another_question.pk,)),
        )
        self.assertEqual(Vote.objects.filter(user=self.user).count(), 2)


class ResultsViewTests(TestCase):
    def setUp(self):
        self.question = create_question(question_text="Favorite season?", days=-1)

    def test_results_show_vote_percentages(self):
        Choice.objects.create(
            question=self.question,
            choice_text="Spring",
            votes=3,
        )
        Choice.objects.create(
            question=self.question,
            choice_text="Autumn",
            votes=1,
        )

        response = self.client.get(
            reverse("polls:results", args=(self.question.pk,))
        )

        self.assertEqual(response.context["total_votes"], 4)
        percentages = [
            choice.vote_percentage
            for choice in response.context["choice_results"]
        ]
        self.assertEqual(percentages, [75.0, 25.0])
        self.assertContains(response, "75.0%")
        self.assertContains(response, "25.0%")

    def test_zero_votes_show_empty_state_and_zero_percentages(self):
        Choice.objects.create(question=self.question, choice_text="Spring")
        Choice.objects.create(question=self.question, choice_text="Autumn")

        response = self.client.get(
            reverse("polls:results", args=(self.question.pk,))
        )

        self.assertEqual(response.context["total_votes"], 0)
        self.assertContains(response, "No votes have been cast yet.")
        self.assertEqual(
            [choice.vote_percentage for choice in response.context["choice_results"]],
            [0, 0],
        )


class AskQuestionViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="poll_creator",
            password="test-pass-123",
        )

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("polls:ask"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("polls:login"), response["Location"])

    def test_authenticated_user_gets_question_and_choice_forms(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("polls:ask"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "polls/ask.html")
        self.assertEqual(len(response.context["choice_formset"]), 2)
        self.assertContains(response, "Add another choice")
        self.assertContains(response, 'data-max-forms="4"')

    def test_valid_submission_creates_question_and_choices(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("polls:ask"),
            {
                "question_text": "Favorite season?",
                "choice_set-TOTAL_FORMS": "2",
                "choice_set-INITIAL_FORMS": "0",
                "choice_set-MIN_NUM_FORMS": "2",
                "choice_set-MAX_NUM_FORMS": "4",
                "choice_set-0-choice_text": "Spring",
                "choice_set-1-choice_text": "Autumn",
            },
        )

        question = Question.objects.get(question_text="Favorite season?")
        self.assertEqual(Choice.objects.filter(question=question).count(), 2)
        self.assertIsNotNone(question.pub_date)
        self.assertEqual(question.created_by, self.user)
        self.assertRedirects(
            response,
            reverse("polls:detail", args=(question.pk,)),
        )

    def test_submission_with_too_few_choices_does_not_create_question(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("polls:ask"),
            {
                "question_text": "Favorite season?",
                "choice_set-TOTAL_FORMS": "1",
                "choice_set-INITIAL_FORMS": "0",
                "choice_set-MIN_NUM_FORMS": "2",
                "choice_set-MAX_NUM_FORMS": "4",
                "choice_set-0-choice_text": "Spring",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Question.objects.count(), 0)
        self.assertTrue(response.context["choice_formset"].non_form_errors())

    def test_submission_with_four_choices_is_allowed(self):
        self.client.force_login(self.user)
        choices = ["Spring", "Summer", "Autumn", "Winter"]
        data = {
            "question_text": "Favorite season?",
            "choice_set-TOTAL_FORMS": "4",
            "choice_set-INITIAL_FORMS": "0",
            "choice_set-MIN_NUM_FORMS": "2",
            "choice_set-MAX_NUM_FORMS": "4",
        }
        data.update({
            f"choice_set-{index}-choice_text": choice
            for index, choice in enumerate(choices)
        })

        response = self.client.post(reverse("polls:ask"), data)

        question = Question.objects.get(question_text="Favorite season?")
        self.assertEqual(Choice.objects.filter(question=question).count(), 4)
        self.assertRedirects(
            response,
            reverse("polls:detail", args=(question.pk,)),
        )

    def test_submission_with_more_than_four_choices_is_rejected(self):
        self.client.force_login(self.user)
        choices = ["Spring", "Summer", "Autumn", "Winter", "Monsoon"]
        data = {
            "question_text": "Favorite season?",
            "choice_set-TOTAL_FORMS": "5",
            "choice_set-INITIAL_FORMS": "0",
            "choice_set-MIN_NUM_FORMS": "2",
            "choice_set-MAX_NUM_FORMS": "4",
        }
        data.update({
            f"choice_set-{index}-choice_text": choice
            for index, choice in enumerate(choices)
        })

        response = self.client.post(reverse("polls:ask"), data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Question.objects.count(), 0)
        self.assertTrue(response.context["choice_formset"].non_form_errors())


class QuestionManagementViewTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="poll_owner",
            password="test-pass-123",
        )
        self.other_user = User.objects.create_user(
            username="other_user",
            password="test-pass-123",
        )
        self.question = Question.objects.create(
            question_text="Favorite season?",
            pub_date=timezone.now(),
            created_by=self.owner,
        )
        self.first_choice = Choice.objects.create(
            question=self.question,
            choice_text="Spring",
        )
        self.second_choice = Choice.objects.create(
            question=self.question,
            choice_text="Autumn",
        )

    def test_owner_can_edit_question_and_choices(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("polls:edit_question", args=(self.question.pk,)),
            {
                "question_text": "Which season do you prefer?",
                "choice_set-TOTAL_FORMS": "2",
                "choice_set-INITIAL_FORMS": "2",
                "choice_set-MIN_NUM_FORMS": "2",
                "choice_set-MAX_NUM_FORMS": "4",
                "choice_set-0-id": str(self.first_choice.pk),
                "choice_set-0-question": str(self.question.pk),
                "choice_set-0-choice_text": "Spring",
                "choice_set-1-id": str(self.second_choice.pk),
                "choice_set-1-question": str(self.question.pk),
                "choice_set-1-choice_text": "Autumn",
            },
        )

        self.question.refresh_from_db()
        self.assertEqual(self.question.question_text, "Which season do you prefer?")
        self.assertRedirects(
            response,
            reverse("polls:detail", args=(self.question.pk,)),
        )

    def test_non_owner_cannot_edit_or_delete_question(self):
        self.client.force_login(self.other_user)

        edit_response = self.client.get(
            reverse("polls:edit_question", args=(self.question.pk,))
        )
        delete_response = self.client.get(
            reverse("polls:delete_question", args=(self.question.pk,))
        )

        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(delete_response.status_code, 404)
        self.assertTrue(Question.objects.filter(pk=self.question.pk).exists())

    def test_owner_must_confirm_delete_with_post(self):
        self.client.force_login(self.owner)
        delete_url = reverse("polls:delete_question", args=(self.question.pk,))

        confirmation = self.client.get(delete_url)
        self.assertEqual(confirmation.status_code, 200)
        self.assertTemplateUsed(confirmation, "polls/delete_question.html")

        response = self.client.post(delete_url)

        self.assertRedirects(response, reverse("polls:index"))
        self.assertFalse(Question.objects.filter(pk=self.question.pk).exists())
        self.assertFalse(Choice.objects.filter(question=self.question).exists())
