from django.contrib import admin

from .models import Connection, Profile, Skill


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "teacher", "id")
    search_fields = ("name", "description", "teacher__username")


@admin.register(Connection)
class ConnectionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "student",
        "teacher",
        "skill",
        "payment_status",
        "chat_unlocked",
        "refund_requested",
    )
    list_filter = ("payment_status", "chat_unlocked", "refund_requested")
    search_fields = ("student__username", "teacher__username", "skill__name")


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "city", "mobile_no", "is_verified", "has_video")
    list_filter = ("role", "city", "is_verified")
    list_editable = ("is_verified",)
    search_fields = ("user__username", "bio")
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "user",
                    "role",
                    "city",
                    "mobile_no",
                    "teaching_field",
                    "experience_years",
                    "teaching_description",
                    "bio",
                    "is_verified",
                )
            },
        ),
        ("Teacher verification", {"fields": ("verification_video",)}),
    )

    @admin.display(description="Video", boolean=True)
    def has_video(self, obj: Profile) -> bool:
        return bool(obj.verification_video)

