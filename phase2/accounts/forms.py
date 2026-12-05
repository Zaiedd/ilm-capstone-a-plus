"""Forms with server-side validation, mirroring the Phase 1 rules."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from catalog.models import Course

User = get_user_model()


def style_fields(form):
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, (forms.CheckboxInput, forms.RadioSelect)):
            continue
        css = "field-input"
        if isinstance(widget, forms.Select):
            css = "field-input field-select"
        widget.attrs.setdefault("class", css)
    return form


class SignUpForm(forms.Form):
    full_name = forms.CharField(
        max_length=120,
        label="Full name",
        error_messages={"required": "Please tell us your name."},
    )
    email = forms.EmailField(
        label="Email address",
        error_messages={
            "required": "Please enter your email address.",
            "invalid": "That does not look like an email address.",
        },
    )
    weekly_goal = forms.IntegerField(
        label="Weekly study goal",
        min_value=1,
        max_value=40,
        initial=5,
        error_messages={
            "required": "Please set a weekly goal.",
            "invalid": "Enter a whole number of lessons.",
            "min_value": "Choose at least 1 lesson per week.",
            "max_value": "Choose 40 lessons per week or fewer.",
        },
    )
    password1 = forms.CharField(
        label="Password",
        widget=forms.PasswordInput,
        error_messages={"required": "Please choose a password."},
    )
    password2 = forms.CharField(
        label="Confirm password",
        widget=forms.PasswordInput,
        error_messages={"required": "Please repeat your password."},
    )
    terms = forms.BooleanField(
        label="I agree to the terms of use",
        error_messages={"required": "Please accept the terms to continue."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style_fields(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(username__iexact=email).exists():
            raise ValidationError("An account with this email already exists.")
        return email

    def clean_full_name(self):
        name = " ".join(self.cleaned_data["full_name"].split())
        if len(name) < 2:
            raise ValidationError("Please enter your full name.")
        return name

    def clean_password1(self):
        password = self.cleaned_data["password1"]
        if len(password) < 8:
            raise ValidationError("Use at least 8 characters.")
        if not any(char.isalpha() for char in password):
            raise ValidationError("Include at least one letter.")
        if not any(char.isdigit() for char in password):
            raise ValidationError("Include at least one number.")
        validate_password(password)
        return password

    def clean(self):
        cleaned = super().clean()
        first = cleaned.get("password1") or self.data.get("password1")
        second = cleaned.get("password2") or self.data.get("password2")
        if first and second and first != second:
            self.add_error("password2", "The two passwords do not match.")
        return cleaned

    def save(self):
        data = self.cleaned_data
        parts = data["full_name"].split(" ", 1)
        user = User.objects.create_user(
            username=data["email"],
            email=data["email"],
            password=data["password1"],
            first_name=parts[0],
            last_name=parts[1] if len(parts) > 1 else "",
        )
        profile = user.profile
        profile.weekly_goal = data["weekly_goal"]
        profile.save(update_fields=["weekly_goal"])
        return user


class SignInForm(AuthenticationForm):
    username = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
        error_messages={"invalid": "That does not look like an email address."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style_fields(self)


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = [
            "title",
            "slug",
            "subtitle",
            "category",
            "level",
            "description",
            "outcomes",
            "hours",
            "instructor",
            "instructor_role",
            "rating",
            "learners",
            "cover",
            "featured",
            "is_published",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "outcomes": forms.Textarea(attrs={"rows": 5}),
        }
        help_texts = {
            "slug": "Used in the URL, for example python-beginners.",
            "cover": "A file name such as images/cover-python.svg from static/images.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style_fields(self)

    def clean_slug(self):
        slug = self.cleaned_data["slug"].strip().lower()
        if " " in slug:
            raise ValidationError("Use hyphens instead of spaces in the slug.")
        return slug
