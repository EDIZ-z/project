from django.conf import settings
from django.db import models


class Profile(models.Model):
    """Extended profile for Django's User (Student or Teacher)."""

    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        TEACHER = "teacher", "Teacher"

    class City(models.TextChoices):
        PUNE = "pune", "Pune"
        AMRAVATI = "amravati", "Amravati"
        NAGPUR = "nagpur", "Nagpur"
        DHULE = "dhule", "Dhule"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
    )
    city = models.CharField(
        max_length=20,
        choices=City.choices,
        default=City.PUNE,
    )
    is_verified = models.BooleanField(default=False)
    bio = models.TextField(blank=True)
    mobile_no = models.CharField(max_length=15, blank=True)
    teaching_field = models.CharField(max_length=200, blank=True)
    teaching_description = models.TextField(blank=True)
    experience_years = models.PositiveIntegerField(default=0)
    verification_video = models.FileField(
        upload_to="verification/",
        blank=True,
        null=True,
        help_text="Teacher intro video for admin review before verification.",
    )

    def __str__(self) -> str:
        return f"{self.user.get_username()} ({self.get_role_display()})"


class Skill(models.Model):
    """Skill offered by a teacher, with optional portfolio image."""

    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="taught_skills",
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="skills/", blank=True, null=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.teacher.get_username()})"


class Connection(models.Model):
    """Student interest in a teacher/skill with payment and chat access."""

    class PaymentStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        REFUND_REQUESTED = "refund_requested", "Refund Requested"
        REFUNDED = "refunded", "Refunded"

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_connections",
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teacher_connections",
    )
    skill = models.ForeignKey(
        Skill,
        on_delete=models.CASCADE,
        related_name="connections",
    )
    payment_status = models.CharField(
        max_length=30,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
    )
    chat_unlocked = models.BooleanField(default=False)
    refund_requested = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "teacher", "skill"],
                name="unique_student_teacher_skill_connection",
            )
        ]

    def __str__(self) -> str:
        return f"{self.student.get_username()} → {self.teacher.get_username()} ({self.skill.name})"
