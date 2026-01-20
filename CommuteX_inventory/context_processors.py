from __future__ import annotations

from typing import Any, Dict

from django.contrib.auth.models import AnonymousUser

from .models import Notification, Announcement, AnnouncementSeen


def _announcements_unseen_count(user) -> int:
    """Count active announcements not yet seen by this user."""
    try:
        active_qs = Announcement.objects.filter(is_active=True)
        seen_count = AnnouncementSeen.objects.filter(
            user=user,
            announcement__is_active=True,
        ).values("announcement_id").distinct().count()
        active_count = active_qs.count()
        unseen = active_count - seen_count
        return unseen if unseen > 0 else 0
    except Exception:
        return 0


def notifications(request) -> Dict[str, Any]:
    """Expose notification data to all templates.

    Provides:
      - notifications_unread_count
      - notifications_latest (latest 7)
    """
    user = getattr(request, "user", None)
    if not user or isinstance(user, AnonymousUser) or not user.is_authenticated:
        return {"notifications_unread_count": 0, "notifications_latest": []}

    qs = Notification.objects.filter(recipient=user).order_by("-created_at")

    profile = getattr(user, 'commute_profile', None)
    is_admin_user = bool(getattr(user, 'is_superuser', False) or getattr(user, 'is_staff', False) or (profile and getattr(profile, 'is_admin', False)))
    return {
        "notifications_unread_count": qs.filter(is_read=False).count(),
        "notifications_latest": list(qs[:7]),
        "commute_profile": profile,
        "is_admin_user": is_admin_user,
        "announcements_unseen_count": _announcements_unseen_count(user),
    }
