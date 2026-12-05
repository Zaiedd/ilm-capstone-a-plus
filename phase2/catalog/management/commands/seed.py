"""Populate the database with the six demo courses and two demo accounts.

Usage:
    python manage.py seed            # create or update, keep existing progress
    python manage.py seed --reset    # rebuild lessons, quizzes and demo progress
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Enrollment, LessonProgress, Profile, QuizAttempt
from catalog.models import Choice, Course, Lesson, Question

User = get_user_model()

COURSES = [
    {
        "slug": "python-beginners",
        "title": "Python for Absolute Beginners",
        "subtitle": "From your first line of code to small real programs. No experience needed.",
        "category": "programming",
        "level": "beginner",
        "instructor": "Hana Adel",
        "instructor_role": "Senior software engineer · 12 years teaching",
        "rating": "4.9",
        "learners": 18400,
        "cover": "images/cover-python.svg",
        "featured": True,
        "hours": 10,
        "description": (
            "A gentle, hands-on introduction to programming. You will write your "
            "first real program in the first ten minutes, then finish with three "
            "small projects you can show to anyone."
        ),
        "outcomes": (
            "Write and run your own Python programs\n"
            "Solve problems step by step, without panic\n"
            "Read error messages and fix your own code\n"
            "Build three small projects from scratch"
        ),
        "lessons": [
            ("What is programming, really?", 9, "The idea behind every program, in plain language."),
            ("Your first program", 12, "Print a message and run it from the terminal."),
            ("Variables and values", 14, "Store text and numbers so you can reuse them."),
            ("Making decisions with if", 16, "Let your program choose what to do next."),
            ("Loops that do the work", 18, "Repeat a block without repeating yourself."),
            ("Functions: reusable magic", 15, "Name a block of code and call it whenever you need it."),
            ("Lists and dictionaries", 20, "Keep many values together and look them up quickly."),
            ("Your first mini project", 22, "Put everything together in a small quiz program."),
        ],
        "quiz": [
            (
                "Which symbol assigns a value to a variable in Python?",
                [("==", False), ("=", True), (":=", False), ("=>", False)],
            ),
            (
                "When does the code inside an if block run?",
                [
                    ("Always", False),
                    ("Only when its condition is true", True),
                    ("Only once per program", False),
                    ("Only inside a loop", False),
                ],
            ),
            (
                "Which line repeats a block of code?",
                [
                    ("if score > 10:", False),
                    ("for item in items:", True),
                    ("def greet():", False),
                    ("import math", False),
                ],
            ),
        ],
    },
    {
        "slug": "algebra-foundations",
        "title": "Algebra That Finally Makes Sense",
        "subtitle": "Visual, step-by-step algebra with instant practice and clear feedback.",
        "category": "mathematics",
        "level": "beginner",
        "instructor": "Omar Magdy",
        "instructor_role": "Maths teacher · 9 years in classrooms",
        "rating": "4.8",
        "learners": 12200,
        "cover": "images/cover-algebra.svg",
        "featured": True,
        "hours": 8,
        "description": (
            "Algebra stops being a set of rules to memorise. You will see why each "
            "step works, practise it immediately, and build the confidence to solve "
            "problems on your own."
        ),
        "outcomes": (
            "Understand expressions, terms and equations\n"
            "Solve one-step and two-step equations\n"
            "Work confidently with brackets and negatives\n"
            "Turn word problems into equations"
        ),
        "lessons": [
            ("Why letters in maths?", 11, "How a letter stands in for a number we do not know yet."),
            ("Expressions and terms", 13, "Read an expression the way you read a sentence."),
            ("Solving one-step equations", 15, "Undo one operation to find the unknown."),
            ("Two-step equations", 16, "Undo two operations in the right order."),
            ("Working with brackets", 18, "Multiply out brackets and keep the balance."),
            ("Negative numbers without fear", 14, "A number line that makes signs obvious."),
            ("Word problems, step by step", 17, "Turn a story into an equation you can solve."),
            ("Practice test with feedback", 20, "Ten questions with worked answers."),
        ],
        "quiz": [
            ("Solve x + 3 = 10.", [("x = 3", False), ("x = 7", True), ("x = 13", False), ("x = 30", False)]),
            ("Solve 2x = 12.", [("x = 6", True), ("x = 10", False), ("x = 14", False), ("x = 24", False)]),
            ("Simplify 3(x + 2).", [("3x + 2", False), ("3x + 6", True), ("x + 6", False), ("3x + 5", False)]),
        ],
    },
    {
        "slug": "english-workplace",
        "title": "English for the Workplace",
        "subtitle": "Practical English for emails, meetings and interviews — built for real life.",
        "category": "languages",
        "level": "intermediate",
        "instructor": "Laila Samir",
        "instructor_role": "Business English coach · 11 years",
        "rating": "4.9",
        "learners": 9600,
        "cover": "images/cover-english.svg",
        "featured": True,
        "hours": 9,
        "description": (
            "Write emails people answer, speak up in meetings, and walk into an "
            "interview knowing what to say. Every lesson ends with a short practice "
            "task you can use at work the same day."
        ),
        "outcomes": (
            "Write clear, polite emails in minutes\n"
            "Speak confidently in short meetings\n"
            "Prepare answers for common interview questions\n"
            "Ask for help and clarify without embarrassment"
        ),
        "lessons": [
            ("The three-line email", 12, "Subject, purpose, next step. Nothing else."),
            ("Tone: friendly but professional", 13, "Choose words that fit the reader."),
            ("Useful phrases for meetings", 15, "Open, agree, disagree and close politely."),
            ("Listening for the main point", 16, "Catch the decision without catching every word."),
            ("Phone and video calls", 14, "Sound natural when you cannot see the other person."),
            ("Interview questions, answered", 18, "Structure a story with situation, action, result."),
            ("Small talk that works", 11, "Three safe topics and two questions to ask."),
            ("Your workplace practice task", 20, "Write and record a short introduction."),
        ],
        "quiz": [
            ("Which subject line is the clearest?", [("Hello", False), ("Quick question about Friday's meeting", True), ("Important!!!", False), ("No subject", False)]),
            ("Which phrase politely asks for clarification?", [("Repeat that.", False), ("Could you say a little more about that?", True), ("I do not understand anything.", False), ("What?", False)]),
            ("In a job interview, a strong answer usually includes...", [("Only your opinion", False), ("A situation, an action and a result", True), ("A long list of hobbies", False), ("An apology", False)]),
        ],
    },
    {
        "slug": "data-science-intro",
        "title": "Introduction to Data Science",
        "subtitle": "Ask better questions, clean messy data, and read charts honestly.",
        "category": "data",
        "level": "beginner",
        "instructor": "Hana Adel",
        "instructor_role": "Data scientist · open-source educator",
        "rating": "4.7",
        "learners": 14300,
        "cover": "images/cover-data.svg",
        "featured": False,
        "hours": 11,
        "description": (
            "Data science is mostly careful thinking plus a few reliable tools. "
            "You will learn to ask a useful question, tidy a messy table, make a "
            "honest chart, and explain what the numbers do and do not prove."
        ),
        "outcomes": (
            "Turn a vague question into something measurable\n"
            "Clean missing and inconsistent values\n"
            "Choose a chart that does not mislead\n"
            "Explain a result to someone who is not a specialist"
        ),
        "lessons": [
            ("What data can and cannot tell you", 12, "Evidence, uncertainty and the limits of a dataset."),
            ("Rows, columns and types", 13, "The shape of a table and why it matters."),
            ("Cleaning missing values", 17, "Drop, fill or flag, with reasons."),
            ("Summary statistics that help", 15, "Mean, median and spread in plain words."),
            ("Charts that do not lie", 16, "Axes, scales and the tricks to avoid."),
            ("Correlation is not cause", 14, "Two variables moving together, and what it means."),
            ("A small real dataset", 20, "From raw file to three clear findings."),
            ("Presenting your findings", 18, "One slide, one message, no jargon."),
        ],
        "quiz": [
            ("A dataset has ages of 18, 19, 20 and 90. Which average describes the group better?", [("Mean", False), ("Median", True), ("Maximum", False), ("Range", False)]),
            ("A chart starts its y-axis at 90 instead of 0. What is the risk?", [("Nothing, it is always fine", False), ("Small differences look huge", True), ("The colours break", False), ("The data disappears", False)]),
            ("Ice cream sales and sunburn rise together. What is the best explanation?", [("Ice cream burns skin", False), ("Hot sunny weather drives both", True), ("Sunburn causes ice cream sales", False), ("It is a coincidence with no cause", False)]),
        ],
    },
    {
        "slug": "design-foundations",
        "title": "Design Foundations: Layout and Colour",
        "subtitle": "Learn to see like a designer, then make pages that feel calm and clear.",
        "category": "design",
        "level": "beginner",
        "instructor": "Mariam Fouad",
        "instructor_role": "Product designer · 8 years",
        "rating": "4.8",
        "learners": 11100,
        "cover": "images/cover-design.svg",
        "featured": False,
        "hours": 7,
        "description": (
            "Good design is mostly a few decisions repeated with care: spacing, "
            "hierarchy, contrast and colour. You will practise each one on real "
            "layouts and finish with a small page you designed yourself."
        ),
        "outcomes": (
            "Build a clear visual hierarchy\n"
            "Use spacing and alignment deliberately\n"
            "Pick accessible colour combinations\n"
            "Design a simple page from a blank canvas"
        ),
        "lessons": [
            ("Design is decisions, not decoration", 10, "What makes a layout feel calm."),
            ("Spacing and the box model", 14, "Margins, padding and breathing room."),
            ("Alignment and grids", 15, "Invisible lines that hold a page together."),
            ("Hierarchy with type", 16, "Size, weight and contrast doing the work."),
            ("Colour with a reason", 17, "A small palette, tested for readability."),
            ("Contrast and accessibility", 13, "Why grey text on white fails."),
            ("Components and consistency", 15, "Reuse instead of reinventing."),
            ("Design your first page", 22, "Apply every lesson to one small screen."),
        ],
        "quiz": [
            ("Which change most improves a cluttered page?", [("More colours", False), ("More spacing and fewer elements", True), ("Smaller text", False), ("More fonts", False)]),
            ("Why is light grey text on a white background a problem?", [("It looks old", False), ("It can fail contrast and be hard to read", True), ("It loads slowly", False), ("It is not allowed in HTML", False)]),
            ("What does visual hierarchy help a reader do?", [("See every element at once", False), ("Know what to read first", True), ("Avoid scrolling", False), ("Memorise the page", False)]),
        ],
    },
    {
        "slug": "first-website",
        "title": "Build Your First Website",
        "subtitle": "HTML, CSS and a little JavaScript — enough to publish a real page.",
        "category": "web",
        "level": "intermediate",
        "instructor": "Youssef Kamal",
        "instructor_role": "Front-end developer · community mentor",
        "rating": "4.8",
        "learners": 15800,
        "cover": "images/cover-web.svg",
        "featured": False,
        "hours": 12,
        "description": (
            "Build a real, responsive page from an empty file. You will write "
            "semantic HTML, style it with modern CSS, add one useful interaction, "
            "and put it online for free."
        ),
        "outcomes": (
            "Write semantic HTML with confidence\n"
            "Style a responsive layout with CSS\n"
            "Add a small interaction in JavaScript\n"
            "Publish a page for free"
        ),
        "lessons": [
            ("How the web actually works", 12, "Browsers, servers and one request."),
            ("HTML that means something", 15, "Headings, lists, links and buttons."),
            ("Your first stylesheet", 16, "Selectors, colours and spacing."),
            ("The box model in practice", 18, "Why your layout keeps breaking."),
            ("Flexbox and simple grids", 20, "Layout without hacks."),
            ("Responsive by default", 17, "Mobile first, then widen."),
            ("A little JavaScript", 19, "One button, one useful change."),
            ("Publish your page", 14, "Free hosting and a link to share."),
        ],
        "quiz": [
            ("Which element is best for the main title of a page?", [("<div>", False), ("<h1>", True), ("<span>", False), ("<p>", False)]),
            ("What does box-sizing: border-box do?", [("Adds a border", False), ("Includes padding and border in the element width", True), ("Removes margins", False), ("Centres the element", False)]),
            ("Which CSS rule makes a layout adapt to small screens?", [("@media (max-width: 640px)", True), ("color: red", False), ("display: block", False), ("font-size: 12px", False)]),
        ],
    },
]

DEMO_LEARNER = {
    "username": "nour@example.com",
    "email": "nour@example.com",
    "password": "Learn1234",
    "first_name": "Nour",
    "last_name": "Hassan",
    "weekly_goal": 5,
}

DEMO_STAFF = {
    "username": "staff@ilm.test",
    "email": "staff@ilm.test",
    "password": "Staff1234",
    "first_name": "Salma",
    "last_name": "Rashad",
    "weekly_goal": 10,
}


class Command(BaseCommand):
    help = "Create the six demo courses, lessons, quizzes and two demo accounts."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Rebuild lessons and quizzes, and reset demo progress.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        reset = options["reset"]

        for data in COURSES:
            payload = {key: value for key, value in data.items() if key not in {"lessons", "quiz"}}
            course, created = Course.objects.update_or_create(
                slug=data["slug"], defaults=payload
            )
            if created or reset:
                course.lessons.all().delete()
                course.questions.all().delete()
                for position, (title, minutes, summary) in enumerate(data["lessons"], 1):
                    Lesson.objects.create(
                        course=course,
                        position=position,
                        title=title,
                        minutes=minutes,
                        summary=summary,
                    )
                for position, (text, choices) in enumerate(data["quiz"], 1):
                    question = Question.objects.create(
                        course=course, position=position, text=text
                    )
                    for choice_text, is_correct in choices:
                        Choice.objects.create(
                            question=question,
                            text=choice_text,
                            is_correct=is_correct,
                        )
            self.stdout.write(f"  course: {course.title}")

        learner = self._user(DEMO_LEARNER, is_staff=False)
        staff = self._user(DEMO_STAFF, is_staff=True, is_superuser=True)

        if reset:
            Enrollment.objects.filter(user__in=[learner, staff]).delete()
        self._demo_progress(learner)

        self.stdout.write(self.style.SUCCESS("Seed complete."))
        self.stdout.write(
            "  learner: nour@example.com / Learn1234\n"
            "  staff:   staff@ilm.test / Staff1234"
        )

    def _user(self, data, is_staff, is_superuser=False):
        user, _ = User.objects.get_or_create(
            username=data["username"],
            defaults={
                "email": data["email"],
                "first_name": data["first_name"],
                "last_name": data["last_name"],
            },
        )
        user.email = data["email"]
        user.first_name = data["first_name"]
        user.last_name = data["last_name"]
        user.is_staff = is_staff
        user.is_superuser = is_superuser
        user.set_password(data["password"])
        user.save()

        profile, _ = Profile.objects.get_or_create(user=user)
        profile.role = Profile.Role.STAFF if is_staff else Profile.Role.LEARNER
        profile.weekly_goal = data["weekly_goal"]
        profile.save()
        return user

    def _demo_progress(self, learner):
        python = Course.objects.filter(slug="python-beginners").first()
        design = Course.objects.filter(slug="design-foundations").first()
        if not python or not design:
            return

        enrollment, _ = Enrollment.objects.get_or_create(user=learner, course=python)
        for lesson in python.lessons.all()[:3]:
            LessonProgress.objects.get_or_create(enrollment=enrollment, lesson=lesson)
        if not enrollment.attempts.exists():
            QuizAttempt.objects.create(enrollment=enrollment, score=2, total=3)

        design_enrollment, _ = Enrollment.objects.get_or_create(
            user=learner, course=design
        )
        first = design.lessons.first()
        if first:
            LessonProgress.objects.get_or_create(
                enrollment=design_enrollment, lesson=first
            )
