from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def ensure_user_profile(sender, instance, created, **kwargs):
    """Every user gets a Profile row for EDIZz fields."""
    Profile.objects.get_or_create(
        user=instance,
        defaults={
            "role": Profile.Role.STUDENT,
            "city": Profile.City.PUNE,
        },
    )
