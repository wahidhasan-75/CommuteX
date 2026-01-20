from django.db import models
from django.conf import settings


class CommuteUser(models.Model):
    auth_user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="commute_profile",
        null=True,
        blank=True,
    )

    user_id = models.CharField(max_length=8, primary_key=True)
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=11, unique=True)
    date_of_birth = models.DateField()
    # Present in the existing DB schema (commute_user.email). Keep nullable.
    email = models.EmailField(max_length=254, null=True, blank=True, unique=True)
    gender = models.CharField(max_length=10)
    street = models.CharField(max_length=100)
    area = models.CharField(max_length=50)
    city = models.CharField(max_length=50)

    is_admin = models.BooleanField(default=False)
    verification_status = models.CharField(
        max_length=20,
        choices=[("Verified", "Verified"), ("Pending", "Pending")],
        default="Pending",
    )

    class Meta:
        db_table = "commute_user"
        managed = False

    def __str__(self):
        return self.name


class Service(models.Model):
    service_id = models.AutoField(primary_key=True)

    route_name = models.CharField(max_length=100)
    start_location = models.CharField(max_length=100)
    end_location = models.CharField(max_length=100)

    cost = models.DecimalField(max_digits=10, decimal_places=2)

    pickup = models.CharField(max_length=100)
    dropoff = models.CharField(max_length=100)

    bus_id = models.IntegerField(null=True, blank=True)
    carpool_id = models.IntegerField(null=True, blank=True)

    vehicle_type = models.CharField(max_length=50)
    all_possible_pickup_location = models.CharField(max_length=255)

    frequency = models.CharField(max_length=50)
    stoppage = models.CharField(max_length=255)
    available_time = models.CharField(max_length=50)

    # keep flexible - your DB already stores multiple values
    service_type = models.CharField(max_length=50)

    class Meta:
        db_table = "commute_service"
        managed = False

    def __str__(self):
        return f"{self.route_name} ({self.service_type})"


class Driver(models.Model):
    """BRACU transport driver information (view-only).

    Maps to the DB table `commute_driver`.
    """

    license_no = models.CharField(max_length=20, primary_key=True)
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=11)
    schedule = models.CharField(max_length=100)

    service = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        db_column="service_id",
        related_name="drivers",
    )

    class Meta:
        db_table = "commute_driver"
        managed = False

    def __str__(self):
        return f"{self.name} ({self.license_no})"

class Booking(models.Model):
    booking_id = models.AutoField(primary_key=True)

    user = models.ForeignKey(
        CommuteUser,
        on_delete=models.CASCADE,
        db_column="user_id",
        to_field="user_id",
        related_name="bookings",
    )

    service = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        db_column="service_id",
        related_name="bookings_related",  # Added related_name
    )

    route_id = models.IntegerField(null=True, blank=True)
    seat_no = models.CharField(max_length=10)
    name = models.CharField(max_length=100)
    date = models.DateField()
    time = models.TimeField()

    seat_availability = models.CharField(max_length=20, default="Pending")

    class Meta:
        db_table = "commute_booking"
        managed = False


class Takes(models.Model):
    id = models.BigAutoField(primary_key=True)

    date_taken = models.DateField()
    time_taken = models.TimeField()

    service = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        db_column="service_id",
        related_name="takes",
    )

    user = models.ForeignKey(
        CommuteUser,
        on_delete=models.CASCADE,
        db_column="user_id",
        to_field="user_id",
        related_name="takes",
    )

    class Meta:
        db_table = "commute_takes"
        managed = False


from django.utils import timezone


def _local_time_now():
    # Returns a time object in the current timezone
    return timezone.localtime(timezone.now()).time()

class Feedback(models.Model):
    feedback_id = models.AutoField(primary_key=True)
    ratings = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.CharField(max_length=255, null=True, blank=True)
    status = models.CharField(
        max_length=20,
        default="Pending",
        choices=[
            ("Pending", "Pending"),
            ("Under Review", "Under Review"),
            ("Resolved", "Resolved"),
            ("Dismissed", "Dismissed"),
        ],
    )
    date = models.DateField(default=timezone.localdate)
    time = models.TimeField(default=_local_time_now)
    # Multiple categories allowed; store as a comma-separated string.
    category = models.CharField(max_length=255)

    # Enforce feedback is always tied to a real user and a real service.
    user = models.ForeignKey(
        CommuteUser,
        on_delete=models.CASCADE,
        db_column="user_id",
        to_field="user_id",
        related_name="feedbacks",
    )

    service_id = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        db_column="service_id",
        related_name="feedbacks",
    )

    class Meta:
        db_table = "commute_feedback"
        managed = False
        constraints = [
            models.UniqueConstraint(fields=["user", "service_id"], name="uniq_feedback_user_service"),
        ]

    def __str__(self):
        return f"Feedback {self.feedback_id} - {self.category}"


class LostFound(models.Model):
    item_id = models.AutoField(primary_key=True)
    reporter_name = models.CharField(max_length=100)
    item_name = models.CharField(max_length=100)
    found = models.CharField(max_length=3)
    lost = models.CharField(max_length=3)
    location_reported = models.CharField(max_length=100)
    date_reported = models.DateField()
    reporter_contact = models.CharField(max_length=11)
    item_details = models.CharField(max_length=255)

    service_id = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        db_column="service_id",
        related_name="lostfound_items",
    )

    class Meta:
        db_table = "commute_lostfound"
        managed = False

    def __str__(self):
        return f"{self.item_name} ({'FOUND' if self.found == 'YES' else 'LOST'})"


class Incident(models.Model):
    """Incident report tied to a specific service.

    Maps to the existing DB table `commute_incident`.
    """

    incident_id = models.AutoField(primary_key=True)

    location = models.CharField(max_length=100)
    reporter_name = models.CharField(max_length=100)
    reporter_contact = models.CharField(max_length=11)

    # We use this as "nature" (Positive / Negative) to match real-world reporting UX.
    incident_type = models.CharField(max_length=50)
    status = models.CharField(max_length=20)

    description = models.CharField(max_length=255)
    title = models.CharField(max_length=100)

    service = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        db_column="service_id",
        related_name="incidents",
    )

    class Meta:
        db_table = "commute_incident"
        managed = False

    def __str__(self):
        return f"Incident {self.incident_id} - {self.title}"


# -----------------------------
# Notifications (new feature)
# -----------------------------


class Notification(models.Model):
    """Lightweight in-app notifications for the navbar bell."""

    TYPE_CARPOOL_JOIN = "carpool_join"
    TYPE_BUS_BOOKING = "bus_booking"
    TYPE_ADMIN = "admin"

    NOTIFICATION_TYPES = [
        (TYPE_CARPOOL_JOIN, "Carpool Join"),
        (TYPE_BUS_BOOKING, "Bus Booking"),
        (TYPE_ADMIN, "Admin Message"),
    ]

    id = models.BigAutoField(primary_key=True)

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )

    notif_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES)
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    # Optional: allows "View All" or future deep links.
    link_url = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "commute_user_notification"
        indexes = [
            models.Index(fields=["recipient", "is_read", "created_at"]),
        ]

    def __str__(self):
        return f"{self.recipient_id}: {self.notif_type} ({'read' if self.is_read else 'unread'})"


# -----------------------------
# Announcements / News Updates
# -----------------------------


class Announcement(models.Model):
    """Official transport announcements published by admins.

    Visible to all authenticated users from the Announcements page.
    Stored in DB table `commute_announcement`.
    """

    announcement_id = models.BigAutoField(primary_key=True)

    title = models.CharField(max_length=120)
    body = models.CharField(max_length=255)

    AUDIENCE_ALL = "All"
    AUDIENCE_BUS = "Bus"
    AUDIENCE_CARPOOL = "Carpool"

    AUDIENCE_CHOICES = [
        (AUDIENCE_ALL, "All"),
        (AUDIENCE_BUS, "Bus"),
        (AUDIENCE_CARPOOL, "Carpool"),
    ]

    audience = models.CharField(max_length=20, choices=AUDIENCE_CHOICES, default=AUDIENCE_ALL)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="announcements_created",
        db_column="created_by_id",
    )

    class Meta:
        db_table = "commute_announcement"
        managed = False
        indexes = [
            models.Index(fields=["is_active", "audience", "created_at"], name="ann_active_aud_created"),
        ]

    def __str__(self):
        return f"{self.title} ({self.audience})"



class AnnouncementSeen(models.Model):
    """Tracks which announcements a user has seen.

    Stored in DB table `commute_announcement_seen`.
    """

    id = models.BigAutoField(primary_key=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="announcement_seen",
    )

    announcement = models.ForeignKey(
        Announcement,
        on_delete=models.CASCADE,
        db_column="announcement_id",
        related_name="seen_by",
    )

    seen_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "commute_announcement_seen"
        managed = False
        constraints = [
            models.UniqueConstraint(fields=["user", "announcement"], name="uniq_user_announcement_seen"),
        ]

    def __str__(self):
        return f"{self.user_id} saw {self.announcement_id}"
