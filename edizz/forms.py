from __future__ import annotations

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import Profile


class EdizzUserCreationForm(UserCreationForm):
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": (
                    "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 "
                    "text-white placeholder:text-slate-500 focus:border-emerald-500 "
                    "focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
                ),
                "placeholder": "Your full name",
            }
        ),
    )
    mobile_no = forms.CharField(
        max_length=15,
        widget=forms.TextInput(
            attrs={
                "class": (
                    "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 "
                    "text-white placeholder:text-slate-500 focus:border-emerald-500 "
                    "focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
                ),
                "placeholder": "Mobile number",
            }
        ),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={
                "class": (
                    "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 "
                    "text-white placeholder:text-slate-500 focus:border-emerald-500 "
                    "focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
                ),
                "placeholder": "Email address",
            }
        ),
    )
    """Sign up with role, city, and optional teacher verification video."""

    role = forms.ChoiceField(
        choices=Profile.Role.choices,
        widget=forms.HiddenInput(),
        initial=Profile.Role.STUDENT,
    )
    city = forms.ChoiceField(
        choices=Profile.City.choices,
        widget=forms.Select(
            attrs={
                "class": (
                    "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 "
                    "text-white focus:border-emerald-500 focus:outline-none focus:ring-2 "
                    "focus:ring-emerald-500/40"
                ),
            }
        ),
    )
    verification_video = forms.FileField(
        required=False,
        help_text="Short intro video for admin review (teachers only).",
        widget=forms.ClearableFileInput(
            attrs={
                "class": (
                    "mt-1 block w-full text-sm text-slate-300 file:mr-4 file:rounded-lg "
                    "file:border-0 file:bg-emerald-600 file:px-4 file:py-2 file:font-semibold "
                    "file:text-slate-950 hover:file:bg-emerald-500"
                ),
                "accept": "video/*",
            }
        ),
    )

    class Meta:
        model = User
        fields = ("username", "password1", "password2")
        widgets = {
            "username": forms.TextInput(
                attrs={
                    "class": (
                        "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 "
                        "text-white placeholder:text-slate-500 focus:border-emerald-500 "
                        "focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
                    ),
                    "autocomplete": "username",
                }
            ),
        }

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["username"].required = False
        self.fields["username"].widget = forms.HiddenInput()
        for name in ("password1", "password2"):
            self.fields[name].widget.attrs.update(
                {
                    "class": (
                        "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 "
                        "text-white focus:border-emerald-500 focus:outline-none focus:ring-2 "
                        "focus:ring-emerald-500/40"
                    ),
                    "autocomplete": "new-password" if name == "password1" else "new-password",
                }
            )

    def clean_username(self) -> str:
        mobile = (self.data.get("mobile_no") or "").strip().replace(" ", "")
        if not mobile:
            raise ValidationError("Mobile number is required.")
        if User.objects.filter(username=mobile).exists():
            raise ValidationError("This mobile number is already registered.")
        return mobile

    def clean(self):
        cleaned = super().clean()
        role = cleaned.get("role")
        video = cleaned.get("verification_video")
        mobile = cleaned.get("mobile_no", "").strip()
        if mobile and (not mobile.isdigit() or len(mobile) < 10):
            raise forms.ValidationError({"mobile_no": "Enter a valid mobile number."})
        if role == Profile.Role.TEACHER and not video:
            raise forms.ValidationError(
                {"verification_video": "Please upload a verification video to register as a teacher."}
            )
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=commit)
        if not commit:
            return user

        profile = user.profile
        user.first_name = self.cleaned_data["full_name"]
        user.email = self.cleaned_data["email"]
        user.username = self.cleaned_data["username"]
        user.save(update_fields=["first_name", "email", "username"])
        profile.role = self.cleaned_data["role"]
        profile.city = self.cleaned_data["city"]
        profile.mobile_no = self.cleaned_data["mobile_no"]
        profile.is_verified = False
        if profile.role == Profile.Role.TEACHER:
            profile.verification_video = self.cleaned_data["verification_video"]
        else:
            profile.verification_video = None
        profile.save(
            update_fields=["role", "city", "mobile_no", "is_verified", "verification_video"]
        )
        return user


class TeacherProfileSetupForm(forms.ModelForm):
    """Initial teacher profile copy after signup."""

    class Meta:
        model = Profile
        fields = ("teaching_field", "experience_years", "teaching_description", "bio")
        widgets = {
            "teaching_field": forms.TextInput(
                attrs={
                    "class": (
                        "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 "
                        "text-white placeholder:text-slate-500 focus:border-emerald-500 "
                        "focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
                    ),
                    "placeholder": "Example: Maths, Guitar, Cricket",
                }
            ),
            "experience_years": forms.NumberInput(
                attrs={
                    "min": 0,
                    "class": (
                        "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 "
                        "text-white placeholder:text-slate-500 focus:border-emerald-500 "
                        "focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
                    ),
                }
            ),
            "teaching_description": forms.Textarea(
                attrs={
                    "rows": 4,
                    "class": (
                        "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 "
                        "text-white placeholder:text-slate-500 focus:border-emerald-500 "
                        "focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
                    ),
                    "placeholder": "Describe your teaching approach...",
                }
            ),
            "bio": forms.Textarea(
                attrs={
                    "rows": 5,
                    "class": (
                        "mt-1 w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 "
                        "text-white placeholder:text-slate-500 focus:border-emerald-500 "
                        "focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
                    ),
                    "placeholder": "Tell students about your experience and teaching style…",
                }
            ),
        }
