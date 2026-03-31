from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .ai import generate_skill_guidance
from .forms import EdizzUserCreationForm, TeacherProfileSetupForm
from .models import Connection, Profile, Skill


class EdizzLoginView(LoginView):
    """Username/password login; uses `next` or LOGIN_REDIRECT_URL (home)."""

    template_name = "registration/login.html"
    redirect_authenticated_user = True


@login_required
def dashboard(request: HttpRequest) -> HttpResponse:
    profile = request.user.profile
    if profile.role == Profile.Role.TEACHER:
        teacher_skills = Skill.objects.filter(teacher=request.user).order_by("name")
        incoming = Connection.objects.filter(teacher=request.user).select_related(
            "student", "skill"
        )
        return render(
            request,
            "edizz/teacher_dashboard.html",
            {
                "teacher_skills": teacher_skills,
                "incoming_connections": incoming,
            },
        )

    return redirect("edizz:skill_search")


@require_http_methods(["GET", "POST"])
def signup(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("edizz:home")

    if request.method == "POST":
        form = EdizzUserCreationForm(request.POST, request.FILES)
    else:
        form = EdizzUserCreationForm()

    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Welcome to EDIZz!")
        if user.profile.role == Profile.Role.TEACHER:
            return redirect("edizz:profile_setup")
        return redirect("edizz:home")

    return render(request, "edizz/signup.html", {"form": form})


@login_required
@require_http_methods(["GET", "POST"])
def profile_setup(request: HttpRequest) -> HttpResponse:
    profile = request.user.profile
    if profile.role != Profile.Role.TEACHER:
        return redirect("edizz:home")

    form = TeacherProfileSetupForm(
        request.POST or None,
        instance=profile,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile saved. Add skills from the admin tools when available.")
        return redirect("edizz:home")

    return render(
        request,
        "edizz/profile_setup.html",
        {
            "form": form,
            "profile": profile,
        },
    )


def home(request: HttpRequest) -> HttpResponse:
    """Landing page with branding + signup/login entry."""
    if request.user.is_authenticated:
        return redirect("edizz:dashboard")

    signup_form = EdizzUserCreationForm()
    return render(
        request,
        "edizz/home.html",
        {
            "signup_form": signup_form,
        },
    )


@require_http_methods(["GET", "POST"])
def skill_search(request: HttpRequest) -> HttpResponse:
    """
    Search: any skill string + city.
    Returns AI roadmap/tips plus teachers in that city whose skills match.
    """
    if request.method == "POST":
        query = (request.POST.get("q") or "").strip()
        city = request.POST.get("city") or Profile.City.PUNE
    else:
        query = (request.GET.get("q") or "").strip()
        city = request.GET.get("city") or request.session.get(
            "edizz_city", Profile.City.PUNE
        )

    request.session["edizz_city"] = city

    ai_payload = generate_skill_guidance(query, city=city)
    teachers_skills: list[dict] = []
    if not request.user.is_authenticated:
        messages.info(request, "Please log in first to search teachers and classes.")
        return redirect("login")

    if request.user.profile.role != Profile.Role.STUDENT:
        messages.info(request, "Teacher accounts use the teacher dashboard.")
        return redirect("edizz:dashboard")

    if query:
        skills = (
            Skill.objects.filter(
                teacher__profile__role=Profile.Role.TEACHER,
                teacher__profile__city=city,
                teacher__profile__is_verified=True,
            )
            .filter(Q(name__icontains=query) | Q(description__icontains=query))
            .select_related("teacher", "teacher__profile")
            .order_by("teacher_id", "name")
        )

        user = request.user if request.user.is_authenticated else None
        for sk in skills:
            unlocked = False
            connection_id = None
            if user and user.is_authenticated:
                conn = Connection.objects.filter(
                    student=user,
                    teacher=sk.teacher,
                    skill=sk,
                    chat_unlocked=True,
                ).first()
                if conn:
                    unlocked = True
                    connection_id = conn.pk

            teachers_skills.append(
                {
                    "skill": sk,
                    "unlocked": unlocked,
                    "connection_id": connection_id,
                }
            )

    return render(
        request,
        "edizz/search_results.html",
        {
            "query": query,
            "city": city,
            "city_label": dict(Profile.City.choices).get(city, city),
            "ai": ai_payload,
            "teachers_skills": teachers_skills,
            "city_choices": Profile.City.choices,
        },
    )


@login_required
@require_POST
def pay_to_connect(request: HttpRequest) -> HttpResponse:
    """Simulates payment: unlocks chat for this student–teacher–skill row."""
    skill = get_object_or_404(Skill, pk=request.POST.get("skill_id"))
    if skill.teacher_id == request.user.id:
        messages.error(request, "You cannot connect to yourself.")
        return redirect("edizz:skill_search")

    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != Profile.Role.STUDENT:
        messages.error(request, "Only students can unlock connections.")
        return redirect("edizz:skill_search")

    conn, _created = Connection.objects.get_or_create(
        student=request.user,
        teacher=skill.teacher,
        skill=skill,
        defaults={
            "payment_status": Connection.PaymentStatus.PENDING,
            "chat_unlocked": False,
            "refund_requested": False,
        },
    )
    conn.chat_unlocked = True
    conn.payment_status = Connection.PaymentStatus.PAID
    conn.save(update_fields=["chat_unlocked", "payment_status"])

    messages.success(request, "Connection unlocked. You can chat and see full details.")
    return redirect("edizz:chat", connection_id=conn.pk)


@login_required
def chat(request: HttpRequest, connection_id: int) -> HttpResponse:
    """Minimal chat shell with refund action for unsatisfied students."""
    conn = get_object_or_404(
        Connection.objects.select_related("teacher", "student", "skill"),
        pk=connection_id,
    )
    if conn.student_id != request.user.id and conn.teacher_id != request.user.id:
        return HttpResponse("Forbidden", status=403)

    return render(
        request,
        "edizz/chat.html",
        {
            "connection": conn,
            "is_student": conn.student_id == request.user.id,
        },
    )


@login_required
@require_POST
def request_refund(request: HttpRequest, connection_id: int) -> HttpResponse:
    """Marks refund request; platform policy: 60% refund (manual/admin follow-up)."""
    conn = get_object_or_404(Connection, pk=connection_id)
    if conn.student_id != request.user.id:
        return HttpResponse("Forbidden", status=403)

    conn.refund_requested = True
    conn.payment_status = Connection.PaymentStatus.REFUND_REQUESTED
    conn.save(update_fields=["refund_requested", "payment_status"])

    messages.info(
        request,
        "Refund request recorded. Our team will process a 60% refund per EDIZz policy.",
    )
    return redirect("edizz:chat", connection_id=conn.pk)
