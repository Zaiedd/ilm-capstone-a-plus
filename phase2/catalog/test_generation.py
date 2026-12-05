"""Tests for AI question generation: extraction, provider parsing, review and publishing."""

import json
import re
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import QuizAttempt

from .models import Choice, Course, GeneratedSet, Question
from .services.extraction import ExtractionError, extract_text, split_into_sections
from .services.generation import (
    GenerationError,
    _load_json,
    _parse,
    _section_groups,
    generate_question_sets,
)

User = get_user_model()


def question_payload(count, prefix="Quiz"):
    return json.dumps(
        {
            "questions": [
                {
                    "section": "S1",
                    "question": f"{prefix} question {index}?",
                    "options": [
                        f"{prefix} {index} option A",
                        f"{prefix} {index} option B",
                        f"{prefix} {index} option C",
                        f"{prefix} {index} option D",
                    ],
                    "correct": index % 4,
                }
                for index in range(1, count + 1)
            ]
        }
    )


class FakeModel:
    """A stand-in for the AI provider that answers the requested count."""

    def __init__(self, short_calls=0, max_questions=None):
        self.calls = 0
        self.short_calls = short_calls
        self.max_questions = max_questions

    def __call__(self, prompt):
        self.calls += 1
        requested = int(
            re.search(r"exactly (\d+) multiple-choice", prompt).group(1)
        )
        count = requested
        if self.calls <= self.short_calls:
            count = max(1, requested - 4)
        if self.max_questions is not None:
            count = min(count, self.max_questions)
        prefix = ("Final" if "final exam" in prompt else "Quiz") + str(self.calls)
        section = re.search(r"### (S\d+):", prompt)
        payload = json.loads(question_payload(count, prefix))
        for item in payload["questions"]:
            item["section"] = section.group(1) if section else "S1"
        return json.dumps(payload)


def draft_items(count, kind, prefix):
    return [
        {
            "kind": kind,
            "text": f"{prefix} {index}",
            "section": "S1",
            "section_title": "Intro",
            "choices": [
                {
                    "text": f"{prefix} {index} option {letter}",
                    "is_correct": letter == 0,
                }
                for letter in range(4)
            ],
        }
        for index in range(count)
    ]


class ExtractionTests(TestCase):
    def test_txt_extraction_and_sections(self):
        text = "Python basics.\n\n" + "A variable stores a value. " * 30
        upload = SimpleUploadedFile("course.txt", text.encode("utf-8"))
        extracted = extract_text(upload)
        self.assertIn("A variable stores a value.", extracted)
        sections = split_into_sections(extracted)
        self.assertGreaterEqual(len(sections), 1)
        self.assertEqual(sections[0]["id"], "S1")
        for paragraph in extracted.split("\n\n"):
            self.assertTrue(
                any(paragraph in section["text"] for section in sections)
            )

    def test_unsupported_extension_is_rejected(self):
        upload = SimpleUploadedFile("course.exe", b"not a course")
        with self.assertRaises(ExtractionError):
            extract_text(upload)

    def test_short_text_is_rejected(self):
        upload = SimpleUploadedFile("course.txt", b"too short")
        with self.assertRaises(ExtractionError):
            extract_text(upload)

    def test_long_text_is_split_under_the_limit(self):
        sections = split_into_sections("word " * 4000, max_chars=500)
        self.assertTrue(sections)
        self.assertTrue(
            all(len(section["text"]) <= 500 for section in sections)
        )


@override_settings(GEMINI_API_KEY="test-key")
class GenerationServiceTests(TestCase):
    sections = [{"id": "S1", "title": "Intro", "text": "Python stores values."}]

    @patch("catalog.services.generation._call_model")
    def test_generates_quiz_and_final_with_coverage(self, call):
        call.side_effect = FakeModel()
        sections = [
            {"id": f"S{i}", "title": f"Part {i}", "text": "Python stores values."}
            for i in range(1, 7)
        ]
        questions, coverage = generate_question_sets(sections)
        self.assertEqual(
            len([item for item in questions if item["kind"] == "quiz"]), 10
        )
        self.assertEqual(
            len([item for item in questions if item["kind"] == "final_exam"]),
            30,
        )
        self.assertEqual(coverage["total"], 6)
        # Batching spreads the final exam over later sections, not just the first.
        self.assertGreaterEqual(coverage["covered"], 3)
        # One quiz call plus three final exam batches.
        self.assertEqual(call.call_count, 4)

    def test_section_groups_are_contiguous_and_complete(self):
        sections = [
            {"id": f"S{i}", "title": str(i), "text": "x"} for i in range(1, 7)
        ]
        groups = _section_groups(sections, 3)
        self.assertEqual(len(groups), 3)
        flat = [section["id"] for group in groups for section in group]
        self.assertEqual(flat, [section["id"] for section in sections])

    def test_json_is_extracted_from_prose(self):
        self.assertEqual(_load_json('Here you go: {"a": 1} done'), {"a": 1})
        self.assertEqual(_load_json('```json\n{"a": 2}\n```'), {"a": 2})
        self.assertIsNone(_load_json("no json here"))

    @patch("catalog.services.generation._call_model")
    def test_a_failed_batch_is_retried(self, call):
        model = FakeModel()
        call.side_effect = lambda prompt: (
            "not json" if call.call_count == 1 else model(prompt)
        )
        questions, _ = generate_question_sets(self.sections)
        self.assertEqual(
            len([item for item in questions if item["kind"] == "quiz"]), 10
        )
        self.assertEqual(
            len([item for item in questions if item["kind"] == "final_exam"]),
            30,
        )

    def test_meta_questions_about_the_document_are_dropped(self):
        payload = json.dumps(
            {
                "questions": [
                    {
                        "section": "S1",
                        "question": "Which of the following is the title of Section S1?",
                        "options": ["a", "b", "c", "d"],
                        "correct": 0,
                    },
                    {
                        "section": "S1",
                        "question": "How is section S1 formatted in the course material?",
                        "options": ["a", "b", "c", "d"],
                        "correct": 1,
                    },
                    {
                        "section": "S1",
                        "question": "What does len('abc') return?",
                        "options": ["2", "3", "4", "an error"],
                        "correct": 1,
                    },
                ]
            }
        )
        parsed = _parse(payload, "quiz", {"S1": {"title": "Intro"}})
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["text"], "What does len('abc') return?")

    @patch("catalog.services.generation._call_model")
    def test_short_answer_is_topped_up(self, call):
        call.side_effect = FakeModel(short_calls=1)
        questions, _ = generate_question_sets(self.sections)
        self.assertEqual(
            len([item for item in questions if item["kind"] == "quiz"]), 10
        )
        self.assertEqual(
            len([item for item in questions if item["kind"] == "final_exam"]),
            30,
        )

    @patch("catalog.services.generation._call_model")
    def test_too_few_questions_raises(self, call):
        call.side_effect = FakeModel(max_questions=3)
        with self.assertRaises(GenerationError):
            generate_question_sets(self.sections)

    def test_missing_api_key_raises(self):
        with override_settings(AI_PROVIDER="gemini", GEMINI_API_KEY=""):
            with self.assertRaises(GenerationError):
                generate_question_sets(self.sections)


class GenerationViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user(
            username="staff@example.com",
            password="Learn1234",
            is_staff=True,
        )
        cls.learner = User.objects.create_user(
            username="learner@example.com",
            password="Learn1234",
        )
        cls.course = Course.objects.create(
            slug="python-test",
            title="Python Test Course",
            category=Course.Category.PROGRAMMING,
            level=Course.Level.BEGINNER,
            description="A test course.",
            instructor="Hana Adel",
        )
        cls.course_text = "Python basics.\n\n" + "A variable stores a value. " * 30

    def upload(self):
        return SimpleUploadedFile(
            "course.txt",
            self.course_text.encode("utf-8"),
            content_type="text/plain",
        )

    def make_draft(self, quiz=10, final=30):
        return GeneratedSet.objects.create(
            course=self.course,
            created_by=self.staff,
            source_name="course.txt",
            source_text=self.course_text,
            sections=[{"id": "S1", "title": "Intro", "text": self.course_text}],
            questions=draft_items(quiz, "quiz", "Quiz")
            + draft_items(final, "final_exam", "Final"),
            coverage={
                "rows": [
                    {"id": "S1", "title": "Intro", "quiz": quiz, "final": final}
                ],
                "covered": 1,
                "total": 1,
            },
        )

    def test_learner_cannot_open_generate_page(self):
        self.client.force_login(self.learner)
        response = self.client.get(
            reverse("course_generate", args=[self.course.slug])
        )
        self.assertRedirects(response, reverse("dashboard"))

    @patch("catalog.services.generation._call_model")
    def test_staff_upload_creates_a_draft(self, call):
        call.side_effect = FakeModel()
        self.client.force_login(self.staff)
        response = self.client.post(
            reverse("course_generate", args=[self.course.slug]),
            {"file": self.upload()},
        )
        draft = GeneratedSet.objects.get()
        self.assertRedirects(
            response, reverse("generation_review", args=[draft.pk])
        )
        self.assertEqual(draft.quiz_count, 10)
        self.assertEqual(draft.final_count, 30)
        self.assertEqual(draft.status, GeneratedSet.Status.DRAFT)

    @patch("catalog.services.generation._call_model")
    def test_generation_error_is_shown_and_nothing_is_saved(self, call):
        call.side_effect = GenerationError("The AI provider is unavailable.")
        self.client.force_login(self.staff)
        response = self.client.post(
            reverse("course_generate", args=[self.course.slug]),
            {"file": self.upload()},
            follow=True,
        )
        self.assertContains(response, "The AI provider is unavailable.")
        self.assertFalse(GeneratedSet.objects.exists())

    def test_review_page_requires_staff(self):
        draft = self.make_draft()
        self.client.force_login(self.learner)
        response = self.client.get(
            reverse("generation_review", args=[draft.pk])
        )
        self.assertRedirects(response, reverse("dashboard"))

    def test_review_page_shows_counts_and_coverage(self):
        draft = self.make_draft()
        self.client.force_login(self.staff)
        response = self.client.get(
            reverse("generation_review", args=[draft.pk])
        )
        self.assertContains(response, "Review before publishing")
        self.assertContains(response, "sections covered")
        self.assertContains(response, "Quiz 1")
        self.assertContains(response, "section-chip")

    def test_publish_creates_both_kinds_and_replaces_existing(self):
        old_quiz = Question.objects.create(
            course=self.course, kind=Question.Kind.QUIZ, position=1, text="Old quiz"
        )
        Choice.objects.create(question=old_quiz, text="Old", is_correct=True)
        old_final = Question.objects.create(
            course=self.course,
            kind=Question.Kind.FINAL_EXAM,
            position=1,
            text="Old final",
        )
        Choice.objects.create(question=old_final, text="Old", is_correct=True)
        draft = self.make_draft()
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("generation_publish", args=[draft.pk]),
            {"publish_quiz": "on", "publish_final_exam": "on"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Question.objects.filter(text="Old quiz").exists())
        self.assertFalse(Question.objects.filter(text="Old final").exists())

        quiz = Question.objects.filter(
            course=self.course, kind=Question.Kind.QUIZ
        )
        final = Question.objects.filter(
            course=self.course, kind=Question.Kind.FINAL_EXAM
        )
        self.assertEqual(quiz.count(), 10)
        self.assertEqual(final.count(), 30)
        self.assertEqual(
            list(quiz.values_list("position", flat=True)), list(range(1, 11))
        )
        for question in quiz:
            self.assertEqual(question.choices.count(), 4)
            self.assertEqual(
                question.choices.filter(is_correct=True).count(), 1
            )
        draft.refresh_from_db()
        self.assertEqual(draft.status, GeneratedSet.Status.PUBLISHED)
        self.assertIsNotNone(draft.published_at)

    def test_publish_only_the_selected_kind(self):
        self.make_draft()
        self.client.force_login(self.staff)
        draft = GeneratedSet.objects.get()
        self.client.post(
            reverse("generation_publish", args=[draft.pk]),
            {"publish_final_exam": "on"},
        )
        self.assertFalse(
            Question.objects.filter(kind=Question.Kind.QUIZ).exists()
        )
        self.assertEqual(
            Question.objects.filter(kind=Question.Kind.FINAL_EXAM).count(), 30
        )

    def test_publish_is_blocked_below_the_minimum(self):
        draft = self.make_draft(quiz=5)
        self.client.force_login(self.staff)
        response = self.client.post(
            reverse("generation_publish", args=[draft.pk])
        )
        self.assertRedirects(
            response, reverse("generation_review", args=[draft.pk])
        )
        self.assertFalse(Question.objects.exists())
        draft.refresh_from_db()
        self.assertEqual(draft.status, GeneratedSet.Status.DRAFT)

    def test_discard_deletes_the_draft(self):
        draft = self.make_draft()
        self.client.force_login(self.staff)
        response = self.client.post(
            reverse("generation_discard", args=[draft.pk])
        )
        self.assertRedirects(
            response, reverse("course_detail", args=[self.course.slug])
        )
        self.assertFalse(GeneratedSet.objects.exists())


class FinalExamFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="learner@example.com",
            email="learner@example.com",
            password="Str0ngPass!23",
        )
        cls.course = Course.objects.create(
            slug="python-test",
            title="Python Test Course",
            category=Course.Category.PROGRAMMING,
            level=Course.Level.BEGINNER,
            description="A test course.",
            instructor="Hana Adel",
        )
        cls.quiz_question = Question.objects.create(
            course=cls.course,
            kind=Question.Kind.QUIZ,
            position=1,
            text="Quiz question?",
        )
        cls.quiz_correct = Choice.objects.create(
            question=cls.quiz_question, text="Quiz right", is_correct=True
        )
        Choice.objects.create(
            question=cls.quiz_question, text="Quiz wrong", is_correct=False
        )
        cls.final_question = Question.objects.create(
            course=cls.course,
            kind=Question.Kind.FINAL_EXAM,
            position=1,
            text="Final question?",
        )
        cls.final_correct = Choice.objects.create(
            question=cls.final_question, text="Final right", is_correct=True
        )
        Choice.objects.create(
            question=cls.final_question, text="Final wrong", is_correct=False
        )

    def test_course_detail_shows_quiz_and_final_exam(self):
        response = self.client.get(self.course.get_absolute_url())
        self.assertContains(response, "Quick quiz")
        self.assertContains(response, "Final exam")
        self.assertContains(response, "Open the final exam (1 question)")

    def test_same_position_is_allowed_for_different_kinds(self):
        self.assertEqual(
            Question.objects.filter(course=self.course, position=1).count(), 2
        )

    def test_final_exam_submission_scores_only_final_questions(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("submit_final_exam", args=[self.course.slug]),
            {f"question_{self.final_question.id}": self.final_correct.id},
        )
        self.assertEqual(response.status_code, 302)
        attempt = QuizAttempt.objects.get()
        self.assertEqual(attempt.kind, QuizAttempt.Kind.FINAL_EXAM)
        self.assertEqual(attempt.score, 1)
        self.assertEqual(attempt.total, 1)

    def test_quiz_submission_ignores_final_questions(self):
        self.client.force_login(self.user)
        self.client.post(
            reverse("submit_quiz", args=[self.course.slug]),
            {f"question_{self.quiz_question.id}": self.quiz_correct.id},
        )
        attempt = QuizAttempt.objects.get()
        self.assertEqual(attempt.kind, QuizAttempt.Kind.QUIZ)
        self.assertEqual(attempt.score, 1)
        self.assertEqual(attempt.total, 1)
