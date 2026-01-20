from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.contrib import messages
from django.db.models import Q
from django.db import IntegrityError

from .forms import SignUpForm

def landing(request):
    return render(request, "landing.html")

def login_view(request):
    if request.user.is_authenticated:
        return redirect("landing")

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect("landing")
        messages.error(request, "Invalid username/password.")
    else:
        form = AuthenticationForm(request)

    return render(request, "login.html", {"form": form})

def signup_view(request):
    if request.user.is_authenticated:
        return redirect("landing")

    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
            except IntegrityError as e:
                # Inline duplicate/unique field validation (no separate error page)
                emsg = str(e).lower()
                if "commute_user" in emsg and ("primary" in emsg or "user_id" in emsg):
                    form.add_error("user_id", "This ID is already in use.")
                if "phone" in emsg:
                    form.add_error("phone", "This phone number is already in use.")
                if "email" in emsg:
                    form.add_error("email", "This email is already in use.")
                if "username" in emsg:
                    form.add_error("username", "This username is already in use.")

                messages.error(request, "Please fix the errors below.")
                return render(request, "signup.html", {"form": form})

            login(request, user)
            return redirect("landing")
        messages.error(request, "Please fix the errors below.")
    else:
        form = SignUpForm()

    return render(request, "signup.html", {"form": form})

def logout_view(request):
    logout(request)
    return redirect("landing")

@login_required
def profile_view(request):
    profile = getattr(request.user, "commute_profile", None)
    return render(request, "profile.html", {"profile_user": profile})


from .models import Service
def service_list(request):
    """Unified service listing with smart search + filters.

    Requirements:
    - Services button shows ALL transport options.
    - Search matches route_name, start/end, pickup/dropoff, and stoppages.
    - Filters work individually and in combination.
    """
    q = (request.GET.get("q") or "").strip()
    st = (request.GET.get("service_type") or "").strip()
    vt = (request.GET.get("vehicle_type") or "").strip()

    qs = Service.objects.all()

    if q:
        qs = qs.filter(
            Q(route_name__icontains=q)
            | Q(start_location__icontains=q)
            | Q(end_location__icontains=q)
            | Q(pickup__icontains=q)
            | Q(dropoff__icontains=q)
            | Q(stoppage__icontains=q)
            | Q(all_possible_pickup_location__icontains=q)
            | Q(vehicle_type__icontains=q)
            | Q(service_type__icontains=q)
        )

    if st:
        qs = qs.filter(service_type=st)

    if vt:
        qs = qs.filter(vehicle_type=vt)

    qs = qs.order_by("route_name", "service_id")

    # Build filter choices from DB for consistency.
    service_type_choices = list(
        Service.objects.values_list("service_type", flat=True).distinct().order_by("service_type")
    )
    vehicle_type_choices = list(
        Service.objects.values_list("vehicle_type", flat=True).distinct().order_by("vehicle_type")
    )

    # Friendly labels for UI.
    st_labels = {
        "bracu_transport": "BRACU / Special Bus",
        "public_transport": "Public Transport",
        "carpool": "Carpool",
    }

    service_type_options = [(v, st_labels.get(v, v)) for v in service_type_choices]

    rows = []
    for s in qs:
        rows.append({
            "s": s,
            "service_type_label": st_labels.get(s.service_type, s.service_type),
        })

    return render(request, "service_list.html", {
        "rows": rows,
        "q": q,
        "selected_service_type": st,
        "selected_vehicle_type": vt,
        "service_type_options": service_type_options,
        "vehicle_type_choices": vehicle_type_choices,
    })


# -----------------------------
# Public Transport (Public Bus + Metro Rail)
# -----------------------------

def public_transport_home(request):
    return render(request, "public_transport_home.html")


def public_bus_list(request):
    q = (request.GET.get("q") or "").strip()
    qs = Service.objects.filter(service_type="public_transport", vehicle_type="Public Bus").order_by("route_name")
    if q:
        qs = qs.filter(
            Q(route_name__icontains=q)
            | Q(start_location__icontains=q)
            | Q(end_location__icontains=q)
            | Q(pickup__icontains=q)
            | Q(dropoff__icontains=q)
            | Q(stoppage__icontains=q)
        )

    rows = []
    for s in qs:
        bus_name = "General"
        route_title = s.route_name
        if ":" in (s.route_name or ""):
            left, right = (s.route_name.split(":", 1) + [""])[:2]
            if left.strip():
                bus_name = left.strip()
            if right.strip():
                route_title = right.strip()
        rows.append({"s": s, "bus_name": bus_name, "route_title": route_title})

    return render(request, "public_bus_list.html", {"rows": rows, "q": q})


def public_metro_list(request):
    q = (request.GET.get("q") or "").strip()
    qs = Service.objects.filter(service_type="public_transport", vehicle_type="Metro Rail").order_by("route_name")
    if q:
        qs = qs.filter(
            Q(route_name__icontains=q)
            | Q(start_location__icontains=q)
            | Q(end_location__icontains=q)
            | Q(pickup__icontains=q)
            | Q(dropoff__icontains=q)
            | Q(stoppage__icontains=q)
        )
    rows = []
    for s in qs:
        line_name = "Metro Rail"
        route_title = s.route_name
        if ":" in (s.route_name or ""):
            left, right = (s.route_name.split(":", 1) + [""])[:2]
            if left.strip():
                line_name = left.strip()
            if right.strip():
                route_title = right.strip()
        rows.append({"s": s, "line_name": line_name, "route_title": route_title})

    return render(request, "public_metro_list.html", {"rows": rows, "q": q})


# -----------------------------
# Notifications (navbar bell)
# -----------------------------


@login_required
def notifications_all(request):
    """Show all notifications for the logged-in user."""
    qs = Notification.objects.filter(recipient=request.user).order_by("-created_at")
    # Optional behavior: opening the page marks everything as read (production-friendly)
    if request.GET.get("mark") == "1":
        qs.filter(is_read=False).update(is_read=True)
    return render(request, "notifications_all.html", {"notifications": qs})


@login_required
def notifications_mark_all_read(request):
    """Mark all notifications as read (called when opening the dropdown)."""
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Invalid method"}, status=405)

    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return JsonResponse({"ok": True, "unread_count": 0})


@login_required
def notifications_mark_one_read(request, notif_id: int):
    """Mark a single notification as read."""
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Invalid method"}, status=405)

    Notification.objects.filter(id=notif_id, recipient=request.user).update(is_read=True)
    unread = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return JsonResponse({"ok": True, "unread_count": unread})



def _notification_is_expired(n, now_dt) -> bool:
    """Notification is expired if:
    - created_at is 1 day old (or more), OR
    - the related booking / ride date-time has already passed.

    This function must never raise.
    """
    try:
        if n.created_at and n.created_at <= (now_dt - timedelta(days=1)):
            return True

        # Bus booking: link to booking ticket
        if n.notif_type == Notification.TYPE_BUS_BOOKING and n.link_url:
            import re
            m = re.search(r"/booking/ticket/(\d+)/", n.link_url)
            if m:
                bid = int(m.group(1))
                try:
                    b = Booking.objects.get(booking_id=bid)
                except Exception:
                    return True

                today = timezone.localdate()
                now_t = now_dt.time()
                if b.date < today:
                    return True
                if b.date == today and b.time <= now_t:
                    return True

        # Carpool: link to pool detail
        if n.notif_type == Notification.TYPE_CARPOOL_JOIN and n.link_url:
            import re
            m = re.search(r"/carpool/pool/(\d+)/", n.link_url)
            if m:
                sid = int(m.group(1))
                try:
                    s = Service.objects.get(service_id=sid)
                except Exception:
                    return True

                # Carpool "date" is inferred from the creator's take date_taken
                t0 = Takes.objects.filter(service_id=sid).order_by("id").first()
                if not t0 or not t0.date_taken:
                    return True

                ride_date = t0.date_taken
                today = timezone.localdate()
                if ride_date < today:
                    return True

                ride_time = _parse_flexible_time_str(getattr(s, 'available_time', '') or '')
                if ride_date == today and ride_time:
                    try:
                        tz = timezone.get_current_timezone()
                        sched = timezone.make_aware(datetime.combine(ride_date, ride_time), tz)
                    except Exception:
                        sched = None
                    if sched and sched <= now_dt:
                        return True

        return False
    except Exception:
        return True


@login_required
def notifications_open(request, notif_id: int):
    """Open a notification.

    - Marks the notification as read
    - If expired -> show 'Notification session expired.' and DO NOT redirect to target
    - If valid -> redirect to the original link_url
    """
    n = get_object_or_404(Notification, id=notif_id, recipient=request.user)

    # Mark read (best-effort)
    try:
        Notification.objects.filter(id=n.id, recipient=request.user).update(is_read=True)
    except Exception:
        pass

    now_dt = timezone.localtime(timezone.now())

    if _notification_is_expired(n, now_dt):
        messages.error(request, "Notification session expired.")
        return redirect("notifications_all")

    if n.link_url:
        return redirect(n.link_url)

    return redirect("notifications_all")

# CommuteX_inventory/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.db import transaction
from django.db.models import Count
from django.utils import timezone
from django.urls import reverse
from datetime import datetime, time as dtime
from datetime import date as ddate
from datetime import timedelta

from .models import Booking, Service, Notification, Driver
from .models import CommuteUser, Takes

from decimal import Decimal, InvalidOperation


def _format_time_12h(tobj):
    """Format a time object as '9:00 AM' (no leading zero)."""
    if not tobj:
        return ""
    try:
        return tobj.strftime("%I:%M %p").lstrip("0")
    except Exception:
        return str(tobj)


def _notify(recipient_user, notif_type: str, message: str, link_url: str = ""):
    """Create a notification row (best-effort; never break core flows)."""
    try:
        if recipient_user and getattr(recipient_user, "is_authenticated", False):
            Notification.objects.create(
                recipient=recipient_user,
                notif_type=notif_type,
                message=message,
                link_url=link_url or "",
            )
    except Exception:
        # Notifications must never break bookings/carpool flows.
        return

BUS_SEAT_ROWS = [chr(ord("A") + i) for i in range(12)]  # A-L (12 rows)
BUS_SEATS = [f"{row}{n}" for row in BUS_SEAT_ROWS for n in range(1, 5)]  # 4 seats per row

# Fixed booking time slots (24h value, human label)
ALLOWED_BOOKING_TIME_SLOTS = [
    ("07:00", "7:00 AM"),
    ("09:00", "9:00 AM"),
    ("14:00", "2:00 PM"),
    ("17:00", "5:00 PM"),
]
ALLOWED_BOOKING_TIMES_SET = {v for (v, _) in ALLOWED_BOOKING_TIME_SLOTS}

def _normalize_time_str(tstr: str) -> str:
    """Return HH:MM (24h) or empty string if invalid."""
    if not tstr:
        return ""
    tstr = str(tstr).strip()
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(tstr, fmt).time().strftime("%H:%M")
        except ValueError:
            continue
    return ""


def _parse_date_str(dstr: str):
    """Parse YYYY-MM-DD to date. Return None if invalid."""
    if not dstr:
        return None
    try:
        return datetime.strptime(str(dstr).strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def _parse_time_obj(time_str: str):
    """Parse normalized HH:MM string into a time object. Return None if invalid."""
    norm = _normalize_time_str(time_str)
    if not norm:
        return None
    try:
        return datetime.strptime(norm, "%H:%M").time()
    except ValueError:
        return None


def _validate_booking_datetime(date_str: str, time_str: str):
    """Validate booking date/time (no past date; no past time on current date).

    Returns: (ok: bool, date_obj, time_obj, error_msg)
    """
    d_obj = _parse_date_str(date_str)
    if not d_obj:
        return False, None, None, "Invalid date."

    t_obj = _parse_time_obj(time_str)
    if not t_obj:
        return False, None, None, "Invalid time slot. Please choose one of the fixed bus times."

    today = timezone.localdate()
    now_t = timezone.localtime(timezone.now()).time()

    tomorrow = today + timedelta(days=1)

    # Only allow booking for Today or Tomorrow
    if d_obj not in (today, tomorrow):
        return False, None, None, "You can only book a ticket for today or tomorrow."

    if d_obj < today:
        return False, None, None, "You cannot book a ticket for a past date."

    # If booking for today, selected time must be strictly in the future.
    if d_obj == today and t_obj <= now_t:
        return False, None, None, "This time has already passed. You cannot book a ticket for a past time."

    return True, d_obj, t_obj, ""

def _is_allowed_time(time_str: str) -> bool:
    return _normalize_time_str(time_str) in ALLOWED_BOOKING_TIMES_SET

def _build_seat_rows():
    """12 rows, 2 seats left + aisle + 2 seats right."""
    rows = []
    for row in BUS_SEAT_ROWS:
        rows.append({
            "row": row,
            "left": [f"{row}1", f"{row}2"],
            "right": [f"{row}3", f"{row}4"],
        })
    return rows

BOOKING_SESSION_KEY = "active_booking_id"

def _get_session_locked_booking(request, profile):
    """Return the booking locked for this login session (if any).

    This enforces: one seat booking per *login session*.
    The lock is cleared when:
    - user cancels the booking, or
    - user logs out (session is flushed).
    """
    if not profile:
        return None

    booking_id = request.session.get(BOOKING_SESSION_KEY)
    if not booking_id:
        return None

    try:
        return Booking.objects.get(
            booking_id=booking_id,
            user=profile,
            seat_availability="Confirmed",
        )
    except Booking.DoesNotExist:
        # stale session value
        request.session.pop(BOOKING_SESSION_KEY, None)
        return None


def _get_confirmed_seats(service_id, date, time):
    qs = Booking.objects.filter(
        service_id=service_id,
        date=date,
        time=time,
        seat_availability="Confirmed"
    ).values_list("seat_no", flat=True)
    return set(qs)

@never_cache
@login_required
def booking_page(request):
    """Seat booking page.

    If the user has already confirmed a booking in this login session,
    they must NOT see the seat-selection screen again.

    Revised rule:
    - Clicking the "Booking" button (or direct URL) after confirmation must
      redirect the user to their Ticket page so they can cancel.
    - Using browser back from the Ticket page must NOT return the user to
      seat-selection; redirect them to Home/Dashboard.
    """
    # Logged in user's CommuteUser profile
    profile = getattr(request.user, "commute_profile", None)
    locked_booking = _get_session_locked_booking(request, profile)
    if locked_booking:
        ref = request.META.get("HTTP_REFERER", "") or ""
        # Back button from ticket -> go Home (do not expose booking page)
        if "/booking/ticket/" in ref:
            return redirect("landing")
        # Any other access to /booking/ while a booking is locked -> show Ticket
        return redirect("booking_ticket", booking_id=locked_booking.booking_id)

    # Only BRACU transport services for this feature
    services = Service.objects.filter(service_type="bracu_transport").order_by("route_name")

    service_id = request.GET.get("service_id")
    date = request.GET.get("date")
    time_raw = request.GET.get("time")
    time = _normalize_time_str(time_raw)

    # Only allow fixed time slots
    if time and not _is_allowed_time(time):
        time = ""

    booked = []
    if service_id and date and time:
        ok_dt, d_obj, t_obj, _err = _validate_booking_datetime(date, time)
        if ok_dt:
            booked = list(_get_confirmed_seats(service_id, d_obj, t_obj))

    drivers = Driver.objects.select_related("service").order_by("service_id", "name")

    return render(request, "booking.html", {
        "services": services,
        "drivers": drivers,
        "seat_layout": BUS_SEATS,
        "seat_rows": _build_seat_rows(),
        "booked_seats": booked,
        "service_id": service_id or "",
        "date": date or "",
        "time": time or "",
        "allowed_times": ALLOWED_BOOKING_TIME_SLOTS,
        "min_date": timezone.localdate().isoformat(),
        "server_now_hhmm": timezone.localtime(timezone.now()).strftime("%H:%M"),
        "active_booking": None,
    })


@login_required
def booked_seats_api(request):
    """Return booked seats for a given service/date/time.

    When booking is locked for this login session, this endpoint is blocked
    to prevent any booking-page interaction via refresh/back/direct URL.
    """
    profile = getattr(request.user, "commute_profile", None)
    if _get_session_locked_booking(request, profile):
        return JsonResponse(
            {"ok": False, "error": "Booking is locked for this login session. Go Home or Cancel your booking."},
            status=403,
        )

    service_id = request.GET.get("service_id")
    date = request.GET.get("date")
    time_raw = request.GET.get("time")
    time = _normalize_time_str(time_raw)

    if not (service_id and date and time):
        return JsonResponse({"ok": False, "error": "Missing service_id/date/time"}, status=400)

    if not _is_allowed_time(time):
        return JsonResponse({"ok": False, "error": "Invalid time slot. Please choose one of the fixed bus times."}, status=400)

    ok_dt, d_obj, t_obj, err = _validate_booking_datetime(date, time)
    if not ok_dt:
        return JsonResponse({"ok": False, "error": err}, status=400)

    booked = list(_get_confirmed_seats(service_id, d_obj, t_obj))
    return JsonResponse({"ok": True, "booked_seats": booked})


@login_required
def create_booking(request):
    """Create/confirm a booking.

    Core rule enforced:
    - A user can book only ONE seat per *login session*.
    - A new booking is allowed only after cancellation OR after logout/login.
    """
    if request.method != "POST":
        return redirect("booking_page")

    service_id = request.POST.get("service_id")
    date = request.POST.get("date")
    time_raw = request.POST.get("time")
    time = _normalize_time_str(time_raw)
    seat_no = (request.POST.get("seat_no") or "").strip().upper()

    if not all([service_id, date, time, seat_no]):
        return JsonResponse({"ok": False, "error": "All fields required"}, status=400)

    # Enforce fixed time slots server-side (no custom time)
    if not _is_allowed_time(time):
        return JsonResponse({"ok": False, "error": "Invalid time slot. Please choose one of the fixed bus times."}, status=400)

    # Strict: no past date, no past time on current date
    ok_dt, d_obj, t_obj, err = _validate_booking_datetime(date, time)
    if not ok_dt:
        return JsonResponse({"ok": False, "error": err}, status=400)

    # ✅ Tomorrow bookings allowed only when today's seats are unavailable for the same service/time
    today = timezone.localdate()
    tomorrow = today + timedelta(days=1)
    now_t = timezone.localtime(timezone.now()).time()
    if d_obj == tomorrow:
        # Only compare with today if booking today is actually possible (time hasn't passed)
        if t_obj > now_t:
            booked_today = len(_get_confirmed_seats(service_id, today, t_obj))
            if booked_today < len(BUS_SEATS):
                return JsonResponse({
                    "ok": False,
                    "error": "You can book for tomorrow only when today's seats are unavailable.",
                }, status=400)

    # Logged in user's CommuteUser profile
    profile = getattr(request.user, "commute_profile", None)
    if not profile:
        return JsonResponse({"ok": False, "error": "No CommuteUser profile linked to this auth user"}, status=400)

    # Session lock: if already booked in this login session -> block
    locked_booking = _get_session_locked_booking(request, profile)
    if locked_booking:
        return JsonResponse({
            "ok": False,
            "error": f"You already confirmed a booking in this login session (Seat {locked_booking.seat_no}). Please cancel it or logout to book again.",
            "active_booking_id": locked_booking.booking_id,
            "redirect_url": reverse("booking_ticket", args=[locked_booking.booking_id]),
        }, status=409)

    service = get_object_or_404(Service, service_id=service_id, service_type="bracu_transport")

    # Transaction prevents double-booking of the same seat
    with transaction.atomic():
        if Booking.objects.select_for_update().filter(
            service_id=service_id,
            date=d_obj,
            time=t_obj,
            seat_no=seat_no,
            seat_availability="Confirmed"
        ).exists():
            return JsonResponse({"ok": False, "error": "Seat already booked"}, status=409)

        booking = Booking.objects.create(
            user=profile,
            service=service,
            route_id=service.service_id,
            seat_no=seat_no,
            name=profile.name,
            date=d_obj,
            time=t_obj,
            seat_availability="Confirmed",
        )

    # Lock booking for this login session
    request.session[BOOKING_SESSION_KEY] = booking.booking_id
    request.session.modified = True

    # 🔔 Notification: bus booking (recipient = same user)
    _notify(
        request.user,
        Notification.TYPE_BUS_BOOKING,
        f"You have successfully booked a seat on the BRACU bus at {_format_time_12h(booking.time)}.",
        link_url=reverse("booking_ticket", args=[booking.booking_id]),
    )

    return JsonResponse({
        "ok": True,
        "message": "Booking confirmed!",
        "booking_id": booking.booking_id,
        "redirect_url": reverse("booking_ticket", args=[booking.booking_id]),
    })


@login_required
def cancel_booking(request, booking_id):
    """Cancel booking and FREE the seat.

    Required behavior:
    - Remove booking row from DB (so seat becomes available).
    - Unlock booking page for this login session.
    """
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Invalid method"}, status=405)

    booking = get_object_or_404(Booking, booking_id=booking_id)

    # only owner can cancel
    profile = getattr(request.user, "commute_profile", None)
    if not profile or booking.user_id != profile.user_id:
        return JsonResponse({"ok": False, "error": "Not allowed"}, status=403)

    # delete booking row
    booking.delete()

    # clear session lock if it was this booking
    if request.session.get(BOOKING_SESSION_KEY) == booking_id:
        request.session.pop(BOOKING_SESSION_KEY, None)
        request.session.modified = True

    return JsonResponse({"ok": True, "message": "Booking cancelled"})


@never_cache
@login_required
def booking_ticket(request, booking_id):
    """Ticket / confirmation page for a booking."""
    booking = get_object_or_404(Booking, booking_id=booking_id)

    profile = getattr(request.user, "commute_profile", None)
    if not profile or booking.user_id != profile.user_id:
        return render(request, "booking_ticket.html", {"not_allowed": True})

    return render(request, "booking_ticket.html", {
        "booking": booking,
        "service": booking.service,
        "profile_user": profile,
    })



# -----------------------------
# Car Pool (uses ONLY existing tables: commute_service + commute_takes)
# -----------------------------

# Curated BRACU -> major Dhaka destinations (simple, realistic, not over-expanded).
# These are used ONLY for the Carpool route dropdown convenience.
CARPOOL_ROUTE_PRESETS = [
    {
        "key": "preset_gulshan_1",
        "route_name": "BRAC University → Gulshan-1",
        "start_location": "BRAC University (Merul Badda)",
        "end_location": "Gulshan-1",
        "pickup": "BRACU Gate (Merul Badda)",
        "dropoff": "Gulshan-1",
        "stoppage": "Notun Bazar, Gulshan-2 Circle",
        "suggested_times": "08:00 AM, 10:00 AM, 02:00 PM, 06:00 PM",
    },
    {
        "key": "preset_gulshan_2",
        "route_name": "BRAC University → Gulshan-2",
        "start_location": "BRAC University (Merul Badda)",
        "end_location": "Gulshan-2",
        "pickup": "BRACU Gate (Merul Badda)",
        "dropoff": "Gulshan-2",
        "stoppage": "Notun Bazar",
        "suggested_times": "08:00 AM, 10:00 AM, 02:00 PM, 06:00 PM",
    },
    {
        "key": "preset_banani",
        "route_name": "BRAC University → Banani",
        "start_location": "BRAC University (Merul Badda)",
        "end_location": "Banani",
        "pickup": "BRACU Gate (Merul Badda)",
        "dropoff": "Banani",
        "stoppage": "Notun Bazar, Gulshan-2 Circle",
        "suggested_times": "08:00 AM, 10:00 AM, 03:00 PM, 07:00 PM",
    },
    {
        "key": "preset_mohakhali",
        "route_name": "BRAC University → Mohakhali",
        "start_location": "BRAC University (Merul Badda)",
        "end_location": "Mohakhali",
        "pickup": "BRACU Gate (Merul Badda)",
        "dropoff": "Mohakhali",
        "stoppage": "Notun Bazar, Gulshan-1",
        "suggested_times": "08:00 AM, 10:00 AM, 03:00 PM, 07:00 PM",
    },
    {
        "key": "preset_uttara",
        "route_name": "BRAC University → Uttara",
        "start_location": "BRAC University (Merul Badda)",
        "end_location": "Uttara",
        "pickup": "BRACU Gate (Merul Badda)",
        "dropoff": "Uttara",
        "stoppage": "Notun Bazar, Kuril, Airport",
        "suggested_times": "07:30 AM, 09:30 AM, 04:30 PM, 08:00 PM",
    },
    {
        "key": "preset_farmgate",
        "route_name": "BRAC University → Farmgate",
        "start_location": "BRAC University (Merul Badda)",
        "end_location": "Farmgate",
        "pickup": "BRACU Gate (Merul Badda)",
        "dropoff": "Farmgate",
        "stoppage": "Notun Bazar, Mohakhali",
        "suggested_times": "08:00 AM, 10:30 AM, 03:30 PM, 07:30 PM",
    },
    {
        "key": "preset_dhanmondi",
        "route_name": "BRAC University → Dhanmondi",
        "start_location": "BRAC University (Merul Badda)",
        "end_location": "Dhanmondi",
        "pickup": "BRACU Gate (Merul Badda)",
        "dropoff": "Dhanmondi",
        "stoppage": "Rampura, Mouchak",
        "suggested_times": "08:00 AM, 11:00 AM, 04:00 PM, 08:00 PM",
    },
    {
        "key": "preset_mirpur_10",
        "route_name": "BRAC University → Mirpur-10",
        "start_location": "BRAC University (Merul Badda)",
        "end_location": "Mirpur-10",
        "pickup": "BRACU Gate (Merul Badda)",
        "dropoff": "Mirpur-10",
        "stoppage": "Mohakhali, Bijoy Sarani, Agargaon",
        "suggested_times": "08:00 AM, 10:30 AM, 04:30 PM, 08:00 PM",
    },
    {
        "key": "preset_motijheel",
        "route_name": "BRAC University → Motijheel",
        "start_location": "BRAC University (Merul Badda)",
        "end_location": "Motijheel",
        "pickup": "BRACU Gate (Merul Badda)",
        "dropoff": "Motijheel",
        "stoppage": "Rampura, Malibagh, Paltan",
        "suggested_times": "08:30 AM, 11:30 AM, 05:00 PM, 08:30 PM",
    },
    {
        "key": "preset_mohammadpur",
        "route_name": "BRAC University → Mohammadpur",
        "start_location": "BRAC University (Merul Badda)",
        "end_location": "Mohammadpur",
        "pickup": "BRACU Gate (Merul Badda)",
        "dropoff": "Mohammadpur",
        "stoppage": "Farmgate, Asad Gate",
        "suggested_times": "08:30 AM, 11:30 AM, 05:00 PM, 08:30 PM",
    },
    {
        "key": "preset_shahbagh",
        "route_name": "BRAC University → Shahbagh",
        "start_location": "BRAC University (Merul Badda)",
        "end_location": "Shahbagh",
        "pickup": "BRACU Gate (Merul Badda)",
        "dropoff": "Shahbagh",
        "stoppage": "Mouchak, Banglamotor",
        "suggested_times": "09:00 AM, 12:00 PM, 05:00 PM, 08:30 PM",
    },
]

def _get_profile(request):
    return getattr(request.user, "commute_profile", None)


def _open_pools_qs():
    # OPEN pool = exactly 1 person in commute_takes
    return (
        Service.objects.filter(service_type="carpool")
        .annotate(takes_count=Count("takes"))
        .filter(takes_count=1)
    )


def _user_open_pools(profile):
    return _open_pools_qs().filter(takes__user=profile)


def _cancel_user_open_pools(profile, exclude_service_id=None):
    """Cancel any OPEN pool created by this user.
    No new DB columns, so cancellation = delete that pool service row (and its takes rows).
    """
    qs = _user_open_pools(profile)
    if exclude_service_id is not None:
        qs = qs.exclude(service_id=exclude_service_id)

    for s in qs.select_for_update():
        Takes.objects.filter(service=s).delete()
        s.delete()



def _parse_flexible_time_str(tstr: str):
    """Parse a flexible time string into a time object (best-effort)."""
    s = (tstr or "").strip()
    if not s:
        return None
    # normalize spacing for AM/PM
    s_norm = " ".join(s.upper().replace("AM", " AM").replace("PM", " PM").split())
    candidates = [s, s_norm]
    fmts = [
        "%H:%M",
        "%H:%M:%S",
        "%I:%M %p",
        "%I:%M%p",
        "%I %p",
        "%H",
    ]
    for cand in candidates:
        for fmt in fmts:
            try:
                return datetime.strptime(cand, fmt).time()
            except Exception:
                continue
    return None


def _carpool_is_expired(service, creator_take, now_dt):
    """A carpool should not appear in Join Pool once its scheduled time has passed."""
    if not creator_take or not getattr(creator_take, 'date_taken', None):
        return True
    ride_date = creator_take.date_taken
    today = now_dt.date()
    if ride_date < today:
        return True
    ride_time = _parse_flexible_time_str(getattr(service, 'available_time', '') or '')
    if ride_date == today and ride_time:
        try:
            tz = timezone.get_current_timezone()
            scheduled = timezone.make_aware(datetime.combine(ride_date, ride_time), tz)
        except Exception:
            scheduled = None
        if scheduled and scheduled <= now_dt:
            return True
    return False

@login_required
def carpool_home(request):
    return render(request, "carpool_home.html")


@login_required
def carpool_create(request):
    """Create a carpool.

    UI rules you asked:
    - Route name is optional: dropdown from BRACU routes
    - If route selected -> auto fill start/end, time dropdown options
    - Pickup/Drop-off optional
    - No frequency / all_possible_pickup_location fields in UI
    - Stoppage optional
    - Available time is flexible (user can type any time). Route choice can only suggest times.
    """

    profile = _get_profile(request)
    if not profile:
        messages.error(request, "No CommuteUser profile linked to this account.")
        return redirect("profile")

    bracu_routes = Service.objects.filter(service_type="bracu_transport").order_by("route_name")

    presets_by_key = {p["key"]: p for p in CARPOOL_ROUTE_PRESETS}

    # unique suggested times (fallback list when no route selected)
    all_times = []
    seen = set()
    for s in bracu_routes:
        for t in (s.available_time or "").split(","):
            tt = t.strip()
            if tt and tt not in seen:
                seen.add(tt)
                all_times.append(tt)

    # include preset suggested times too
    for p in CARPOOL_ROUTE_PRESETS:
        for t in (p.get("suggested_times") or "").split(","):
            tt = t.strip()
            if tt and tt not in seen:
                seen.add(tt)
                all_times.append(tt)

    if request.method == "POST":
        def g(name):
            return (request.POST.get(name) or "").strip()

        # --- Carpool Date/Time Validation (logic-only update) ---
        # Required rules:
        # 1) Date can be ONLY Today or Tomorrow.
        # 2) If Date = Today, selected time must be in the future.
        # Notes:
        # - We do NOT require UI changes. If the form does not submit a date,
        #   we default to Today.
        # - We accept multiple possible field names to stay compatible with
        #   existing templates/forms.
        ride_date_raw = g("ride_date") or g("date") or g("date_taken")
        today = timezone.localdate()
        tomorrow = today + timedelta(days=1)

        ride_date = today
        if ride_date_raw:
            try:
                # HTML date input is typically YYYY-MM-DD
                ride_date = datetime.strptime(ride_date_raw, "%Y-%m-%d").date()
            except Exception:
                messages.error(request, "Invalid date format.")
                return redirect("carpool_create")

        if ride_date not in (today, tomorrow):
            messages.error(request, "Carpool can be created only for today or tomorrow.")
            return redirect("carpool_create")

        route_service_id = g("route_service_id")  # optional dropdown (BRACU route OR preset key)
        start_location = g("start_location")
        end_location = g("end_location")
        pickup = g("pickup")         # optional
        dropoff = g("dropoff")       # optional
        stoppage = g("stoppage")     # optional
        vehicle_type = g("vehicle_type")
        available_time = g("available_time")
        cost_raw = g("cost")

        selected_route = None
        selected_preset = None
        if route_service_id:
            # 1) Preset route (static, realistic BRACU destinations)
            if route_service_id in presets_by_key:
                selected_preset = presets_by_key[route_service_id]
            else:
                # 2) Existing BRACU transport route from DB (numeric service_id)
                try:
                    selected_route = Service.objects.get(
                        service_id=int(route_service_id),
                        service_type="bracu_transport",
                    )
                except Exception:
                    selected_route = None

        # Auto-fill start/end if a route is selected
        if selected_route:
            if not start_location:
                start_location = selected_route.start_location
            if not end_location:
                end_location = selected_route.end_location

        if selected_preset:
            if not start_location:
                start_location = selected_preset.get("start_location") or start_location
            if not end_location:
                end_location = selected_preset.get("end_location") or end_location

        if not start_location or not end_location:
            messages.error(request, "Start and end location are required (select a route or type them).")
            return redirect("carpool_create")

        if not available_time:
            messages.error(request, "Please enter an available time.")
            return redirect("carpool_create")

        # Past-time block (only when Date = Today)
        # Keep time input flexible, but ensure it's a valid time value.
        time_candidate = (available_time.split(",", 1)[0] or "").strip()
        ride_time = _parse_flexible_time_str(time_candidate)
        if not ride_time:
            messages.error(request, "Please enter a valid time (e.g., 08:30 AM).")
            return redirect("carpool_create")

        if ride_date == today:
            now_dt = timezone.localtime(timezone.now())
            try:
                tz = timezone.get_current_timezone()
                scheduled_dt = timezone.make_aware(datetime.combine(ride_date, ride_time), tz)
            except Exception:
                scheduled_dt = None
            if scheduled_dt and scheduled_dt <= now_dt:
                messages.error(request, "Carpool cannot be created for a past time.")
                return redirect("carpool_create")

        if not vehicle_type:
            messages.error(request, "Please select a vehicle type.")
            return redirect("carpool_create")

        try:
            cost = Decimal(cost_raw)
            if cost <= 0:
                raise InvalidOperation
        except Exception:
            messages.error(request, "Cost must be a positive number (example: 50.00).")
            return redirect("carpool_create")

        # Route name optional -> use selected route / preset name or generate
        if selected_route:
            route_name = selected_route.route_name
        elif selected_preset:
            route_name = selected_preset.get("route_name") or f"{start_location} → {end_location}"
        else:
            route_name = f"{start_location} → {end_location}"

        # pickup/dropoff optional -> fill from route/preset or N/A (DB is NOT NULL)
        if not pickup:
            if selected_route:
                pickup = selected_route.pickup
            elif selected_preset:
                pickup = selected_preset.get("pickup") or "N/A"
            else:
                pickup = "N/A"
        if not dropoff:
            if selected_route:
                dropoff = selected_route.dropoff
            elif selected_preset:
                dropoff = selected_preset.get("dropoff") or "N/A"
            else:
                dropoff = "N/A"

        # stoppage optional -> fill from route/preset or N/A
        if not stoppage:
            if selected_route:
                stoppage = selected_route.stoppage
            elif selected_preset:
                stoppage = selected_preset.get("stoppage") or "N/A"
            else:
                stoppage = "N/A"

        # Not shown in UI but required by DB -> fill safely
        if selected_route:
            frequency = selected_route.frequency
            all_possible_pickup_location = selected_route.all_possible_pickup_location
        else:
            # carpool is scheduled on-demand; keep it simple
            frequency = "On demand"
            # Use a sensible summary (keeps DB NOT NULL without adding new schema)
            all_possible_pickup_location = ", ".join([x for x in [pickup, stoppage] if x and x != "N/A"])
            if not all_possible_pickup_location:
                all_possible_pickup_location = "N/A"

        with transaction.atomic():
            # ✅ If user already created an OPEN pool, cancel it so they can create again
            _cancel_user_open_pools(profile)

            pool_service = Service.objects.create(
                route_name=route_name,
                start_location=start_location,
                end_location=end_location,
                cost=cost,
                pickup=pickup,
                dropoff=dropoff,
                bus_id=None,
                carpool_id=None,
                vehicle_type=vehicle_type,
                all_possible_pickup_location=all_possible_pickup_location,
                frequency=frequency,
                stoppage=stoppage,
                available_time=available_time,
                service_type="carpool",
            )

            # Link carpool_id to itself
            pool_service.carpool_id = pool_service.service_id
            pool_service.save(update_fields=["carpool_id"])

            # Creator is stored in commute_takes
            Takes.objects.create(
                user=profile,
                service=pool_service,
                date_taken=ride_date,
                time_taken=ride_time,
            )

        messages.success(request, "Pool created successfully! Now wait for someone to accept.")
        # Show the waiting section on the SAME create page (until someone joins).
        return redirect("carpool_create")

    # Waiting section: user's latest OPEN pool (1 person) or latest MATCHED pool (2+ people)
    open_pool = _user_open_pools(profile).order_by("-service_id").first()
    matched_pool = (
        Service.objects.filter(service_type="carpool")
        .annotate(takes_count=Count("takes"))
        .filter(takes__user=profile, takes_count__gte=2)
        .order_by("-service_id")
        .first()
    )

    return render(request, "carpool_create.html", {
        "bracu_routes": bracu_routes,
        "route_presets": CARPOOL_ROUTE_PRESETS,
        "all_times": all_times,
        "open_pool": open_pool,
        "matched_pool": matched_pool,
    })


@login_required
def carpool_cancel(request, service_id):
    """Cancel an OPEN carpool created by the current user.

    Behavior:
    - Deletes the carpool from the database (Service row) and all related Takes rows.
    - The pool disappears from any listings immediately.
    """
    if request.method != "POST":
        return redirect("carpool_create")

    profile = _get_profile(request)
    if not profile:
        messages.error(request, "No CommuteUser profile linked to this account.")
        return redirect("profile")

    with transaction.atomic():
        service = get_object_or_404(
            Service.objects.select_for_update(),
            service_id=service_id,
            service_type="carpool",
        )

        takes = list(
            Takes.objects.select_for_update()
            .filter(service=service)
            .select_related("user")
            .order_by("id")
        )

        # Only allow cancelling an OPEN pool (exactly 1 person) where the creator is the current user.
        if len(takes) != 1 or takes[0].user_id != profile.user_id:
            # If already matched, the waiting section should not be shown anyway.
            messages.error(request, "You can only cancel your own open pool.")
            return redirect("carpool_create")

        Takes.objects.filter(service=service).delete()
        service.delete()

    messages.success(request, "Carpool cancelled.")
    return redirect("carpool_create")


@login_required
def carpool_join(request):
    """List all OPEN pools (1 person only). Excludes your own OPEN pool.

    Updated rule:
    - Pools whose scheduled time has already passed must NOT appear in Join Pool.
    """
    profile = _get_profile(request)
    if not profile:
        messages.error(request, "No CommuteUser profile linked to this account.")
        return redirect("profile")

    pools_qs = _open_pools_qs().exclude(takes__user=profile).order_by("-service_id")
    pools_list = list(pools_qs)

    # map creator (only one take exists for OPEN pools)
    service_ids = [p.service_id for p in pools_list]
    creator_takes = Takes.objects.filter(service_id__in=service_ids).select_related("user").order_by("id")

    creator_by_service = {}
    take_by_service = {}
    for t in creator_takes:
        if t.service_id not in creator_by_service:
            creator_by_service[t.service_id] = t.user
            take_by_service[t.service_id] = t

    now_dt = timezone.localtime(timezone.now())

    pools = []
    for p in pools_list:
        ct = take_by_service.get(p.service_id)
        if _carpool_is_expired(p, ct, now_dt):
            continue
        pools.append(p)

    # Keep only creators for the remaining pools
    active_ids = {p.service_id for p in pools}
    creator_by_service = {sid: u for sid, u in creator_by_service.items() if sid in active_ids}

    return render(request, "carpool_join.html", {
        "pools": pools,
        "creator_by_service": creator_by_service,
    })


@login_required
def carpool_join_confirm(request, service_id):
    """Join an OPEN pool. If you have your own OPEN pool, cancel it automatically."""
    if request.method != "POST":
        return redirect("carpool_join")

    profile = _get_profile(request)
    if not profile:
        messages.error(request, "No CommuteUser profile linked to this account.")
        return redirect("profile")

    with transaction.atomic():
        # lock target service
        service = get_object_or_404(
            Service.objects.select_for_update(),
            service_id=service_id,
            service_type="carpool",
        )

        # lock takes rows for that service
        takes = list(
            Takes.objects.select_for_update()
            .filter(service=service)
            .select_related("user")
            .order_by("id")
        )

        if len(takes) == 0:
            messages.error(request, "This pool is invalid.")
            return redirect("carpool_join")

        if len(takes) >= 2:
            messages.error(request, "This pool is already matched.")
            return redirect("carpool_join")

        creator = takes[0].user
        if creator.user_id == profile.user_id:
            messages.error(request, "You can’t join your own pool.")
            return redirect("carpool_join")

        # ✅ cancel user's own OPEN pool(s) automatically
        _cancel_user_open_pools(profile, exclude_service_id=service.service_id)

        # join = add second person
        Takes.objects.create(
            user=profile,
            service=service,
            date_taken=timezone.localdate(),
            time_taken=timezone.localtime(timezone.now()).time(),
        )

        # 🔔 Notification: someone joined creator's carpool
        joiner_label = profile.name or profile.user_id
        creator_auth = getattr(creator, "auth_user", None)
        _notify(
            creator_auth,
            Notification.TYPE_CARPOOL_JOIN,
            f"User {joiner_label} has joined your carpool.",
            link_url=reverse("carpool_pool_detail", args=[service.service_id]),
        )

    messages.success(request, "Matched! You can now create/join again anytime.")
    return redirect("carpool_pool_detail", service_id=service_id)


@login_required
def carpool_pool_detail(request, service_id):
    """Show pool details and 'Passenger Info' (the other person) when matched."""
    profile = _get_profile(request)
    if not profile:
        messages.error(request, "No CommuteUser profile linked to this account.")
        return redirect("profile")

    service = get_object_or_404(Service, service_id=service_id, service_type="carpool")

    takes = list(
        Takes.objects.filter(service=service)
        .select_related("user")
        .order_by("id")
    )

    allowed_ids = {t.user_id for t in takes}
    if profile.user_id not in allowed_ids:
        messages.error(request, "You are not part of this pool.")
        return redirect("carpool_join")

    creator = takes[0].user if len(takes) >= 1 else None
    joiner = takes[1].user if len(takes) >= 2 else None

    passenger = None
    if creator and joiner:
        passenger = joiner if profile.user_id == creator.user_id else creator

    return render(request, "carpool_detail.html", {
        "service": service,
        "creator": creator,
        "joiner": joiner,
        "passenger": passenger,
    })


@login_required
def carpool_creator_profile(request, service_id):
    service = get_object_or_404(Service, service_id=service_id, service_type="carpool")
    creator_take = Takes.objects.filter(service=service).select_related("user").order_by("id").first()
    if not creator_take:
        messages.error(request, "Creator not found.")
        return redirect("carpool_join")

    return render(request, "carpool_creator_profile.html", {
        "creator": creator_take.user,
        "service": service,
    })
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from .forms import FeedbackForm, LostFoundReportForm, LostFoundStatusForm
from .models import Service

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.contrib import messages
from .forms import FeedbackForm
from .models import Feedback

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.contrib import messages
from .forms import FeedbackForm
from .models import Feedback, Service

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.contrib import messages
from .forms import FeedbackForm, IncidentReportForm
from .models import CommuteUser, Feedback, LostFound, Incident

def _service_kind(service: Service) -> str:
    """Normalize service kind for feedback logic."""
    st = (service.service_type or "").strip().lower()
    if st == "carpool" or service.carpool_id is not None:
        return "CARPOOL"
    return "BRACU_BUS"


def _user_completed_services(profile):
    """Return a list of Service objects that are completed and participated by the user."""
    today = timezone.localdate()
    now_t = timezone.localtime(timezone.now()).time()

    # Completed BRACU bus: any confirmed booking in the past
    bus_service_ids = set()
    for b in (
        Booking.objects
        .filter(user=profile, seat_availability="Confirmed")
        .select_related("service")
        .order_by("-booking_id")
    ):
        if b.date < today or (b.date == today and b.time <= now_t):
            bus_service_ids.add(b.service_id)

    bus_services = list(
        Service.objects.filter(service_id__in=bus_service_ids)
        .order_by("-service_id")
    )

    # Completed CARPOOL: matched pools (2+ people) where user is a participant
    carpool_services = list(
        Service.objects.filter(service_type="carpool")
        .annotate(takes_count=Count("takes"))
        .filter(takes__user=profile, takes_count__gte=2)
        .order_by("-service_id")
    )

    # Merge while preserving order (carpool newest first, then bus newest)
    services = carpool_services + bus_services
    # De-dup by service_id just in case
    seen = set()
    out = []
    for s in services:
        if s.service_id in seen:
            continue
        seen.add(s.service_id)
        out.append(s)
    return out


@login_required
@never_cache
def feedback_page(request):
    """Entry page: show only completed services for the logged-in student."""
    profile = getattr(request.user, "commute_profile", None)
    if not profile:
        messages.error(request, "No CommuteUser profile found.")
        return redirect("landing")

    services = _user_completed_services(profile)
    feedback_by_service = {
        fb.service_id_id: fb
        for fb in Feedback.objects.filter(user=profile, service_id__in=[s.service_id for s in services])
    }

    rows = [{"service": s, "feedback": feedback_by_service.get(s.service_id)} for s in services]

    return render(request, "feedback_entry.html", {
        "rows": rows,
    })


@login_required
@never_cache
def feedback_create(request, service_id):
    """Submit feedback for a single eligible (completed + participated) service."""
    profile = getattr(request.user, "commute_profile", None)
    if not profile:
        messages.error(request, "No CommuteUser profile found.")
        return redirect("landing")

    eligible_ids = {s.service_id for s in _user_completed_services(profile)}
    if service_id not in eligible_ids:
        messages.error(request, "You can only submit feedback for your completed services.")
        return redirect("feedback_page")

    service = get_object_or_404(Service, service_id=service_id)

    existing = Feedback.objects.filter(user=profile, service_id=service).first()
    if existing:
        return redirect("feedback_detail", feedback_id=existing.feedback_id)

    kind = _service_kind(service)

    if request.method == "POST":
        form = FeedbackForm(request.POST, service_kind=kind)
        if form.is_valid():
            categories = form.cleaned_data.get("category") or []
            comment = (form.cleaned_data.get("comment") or "").strip()
            ratings = int(form.cleaned_data.get("ratings"))

            Feedback.objects.create(
                user=profile,
                service_id=service,
                ratings=ratings,
                comment=comment or None,
                category=", ".join(categories),
                status="Pending",
            )
            messages.success(request, "Thank you! Your feedback has been submitted.")
            return redirect("feedback_page")

        messages.error(request, "Please fix the errors below and try again.")
    else:
        form = FeedbackForm(service_kind=kind)

    return render(request, "feedback_form.html", {
        "form": form,
        "service": service,
        "service_kind": kind,
    })


@login_required
@never_cache
def incident_create(request, service_id):
    """Report an incident for a completed service.

    Real-world logic:
    - Only available for a service the user actually took (same eligibility as feedback).
    - Incident is tied to the service; reporter identity is captured from profile.
    """
    profile = getattr(request.user, "commute_profile", None)
    if not profile:
        messages.error(request, "No CommuteUser profile found.")
        return redirect("landing")

    eligible_ids = {s.service_id for s in _user_completed_services(profile)}
    if service_id not in eligible_ids:
        messages.error(request, "You can only report incidents for your completed services.")
        return redirect("feedback_page")

    service = get_object_or_404(Service, service_id=service_id)
    kind = _service_kind(service)

    if request.method == "POST":
        form = IncidentReportForm(request.POST, service_kind=kind)
        if form.is_valid():
            nature = form.cleaned_data.get("nature")
            category = form.cleaned_data.get("category")
            description = (form.cleaned_data.get("description") or "").strip()

            Incident.objects.create(
                service=service,
                reporter_name=profile.name,
                reporter_contact=profile.phone,
                location=(service.pickup or service.start_location or "—"),
                incident_type=nature,
                title=category,
                description=description,
                status="Pending",
            )
            messages.success(request, "Incident report submitted. Our team will review it.")
            return redirect("feedback_page")

        messages.error(request, "Please fix the errors below and try again.")
    else:
        form = IncidentReportForm(service_kind=kind)

    return render(request, "incident_report.html", {
        "form": form,
        "service": service,
        "service_kind": kind,
    })


@login_required
@never_cache
def feedback_detail(request, feedback_id):
    profile = getattr(request.user, "commute_profile", None)
    if not profile:
        messages.error(request, "No CommuteUser profile found.")
        return redirect("landing")

    fb = get_object_or_404(Feedback, feedback_id=feedback_id, user=profile)
    service = fb.service_id
    kind = _service_kind(service)
    return render(request, "feedback_detail.html", {
        "fb": fb,
        "service": service,
        "service_kind": kind,
    })



def _lf_flags(report_type: str):
    rt = (report_type or "").strip().upper()
    if rt == "FOUND":
        return ("NO", "YES")  # lost, found
    return ("YES", "NO")      # lost, found


@login_required
@never_cache
def lostfound_page(request):
    """Entry page: show only completed services used by the logged-in student."""
    profile = getattr(request.user, "commute_profile", None)
    if not profile:
        messages.error(request, "No CommuteUser profile found.")
        return redirect("landing")

    services = _user_completed_services(profile)

    existing_by_service = {
        lf.service_id_id: lf
        for lf in LostFound.objects.filter(
            reporter_contact=profile.phone,
            service_id__in=[s.service_id for s in services],
        ).select_related("service_id")
    }

    rows = [{"service": s, "report": existing_by_service.get(s.service_id)} for s in services]

    return render(request, "lostfound_entry.html", {"rows": rows})


@login_required
@never_cache
def lostfound_create(request, service_id):
    """Create a Lost/Found report for an eligible (completed + participated) service."""
    profile = getattr(request.user, "commute_profile", None)
    if not profile:
        messages.error(request, "No CommuteUser profile found.")
        return redirect("landing")

    eligible_ids = {s.service_id for s in _user_completed_services(profile)}
    if service_id not in eligible_ids:
        messages.error(request, "You can report items only for your completed services.")
        return redirect("lostfound_page")

    service = get_object_or_404(Service, service_id=service_id)

    existing = LostFound.objects.filter(
        reporter_contact=profile.phone,
        service_id=service,
    ).first()
    if existing:
        return redirect("lostfound_detail", item_id=existing.item_id)

    if request.method == "POST":
        form = LostFoundReportForm(request.POST, reporter_contact_initial=profile.phone)
        if form.is_valid():
            report_type = form.cleaned_data["report_type"]
            item_name = (form.cleaned_data["item_name"] or "").strip()
            item_details = (form.cleaned_data["item_details"] or "").strip()
            location_reported = form.cleaned_data["location_reported"]

            # Enforce reporter identity and uniqueness by phone
            reporter_contact = profile.phone

            lost_v, found_v = _lf_flags(report_type)

            lf = LostFound.objects.create(
                reporter_name=profile.name,
                item_name=item_name,
                found=found_v,
                lost=lost_v,
                location_reported=location_reported,
                date_reported=timezone.localdate(),
                reporter_contact=reporter_contact,
                item_details=item_details,
                service_id=service,
            )
            messages.success(request, "Your report has been submitted.")
            return redirect("lostfound_detail", item_id=lf.item_id)

        messages.error(request, "Please fix the errors below and try again.")
    else:
        form = LostFoundReportForm(reporter_contact_initial=profile.phone)

    return render(request, "lostfound_form.html", {
        "form": form,
        "service": service,
    })


def _norm(s):
    return (s or "").strip().lower()


@login_required
@never_cache
def lostfound_detail(request, item_id):
    """View a single report (and matches) but only if the service was used by the student."""
    profile = getattr(request.user, "commute_profile", None)
    if not profile:
        messages.error(request, "No CommuteUser profile found.")
        return redirect("landing")

    lf = get_object_or_404(LostFound, item_id=item_id)
    service = lf.service_id

    eligible_ids = {s.service_id for s in _user_completed_services(profile)}
    if service.service_id not in eligible_ids:
        messages.error(request, "You can view reports only for your completed services.")
        return redirect("lostfound_page")

    is_owner = (lf.reporter_contact == profile.phone)

    # Opposite-type matching within the same service
    if lf.lost == "YES":
        opposite_qs = LostFound.objects.filter(service_id=service, found="YES", lost="NO")
        my_type_label = "Lost"
        opposite_label = "Found"
    else:
        opposite_qs = LostFound.objects.filter(service_id=service, lost="YES", found="NO")
        my_type_label = "Found"
        opposite_label = "Lost"

    opp_list = list(opposite_qs.order_by("-date_reported", "-item_id")[:200])

    def score_match(a: LostFound, b: LostFound) -> int:
        score = 0
        an = _norm(a.item_name)
        bn = _norm(b.item_name)
        if an and bn and an == bn:
            score += 3
        elif an and bn and (an in bn or bn in an):
            score += 1

        if _norm(a.location_reported) == _norm(b.location_reported):
            score += 2

        if a.date_reported == b.date_reported:
            score += 2

        return score

    matches = []
    for other in opp_list:
        sc = score_match(lf, other)
        if sc > 0:
            matches.append({"item": other, "score": sc})
    matches.sort(key=lambda x: (-x["score"], x["item"].date_reported, x["item"].item_id))

    # All reports in this service (for context)
    lost_items = LostFound.objects.filter(service_id=service, lost="YES", found="NO").order_by("-date_reported", "-item_id")[:200]
    found_items = LostFound.objects.filter(service_id=service, found="YES", lost="NO").order_by("-date_reported", "-item_id")[:200]

    status_form = LostFoundStatusForm(
        initial={"status_type": "FOUND" if lf.found == "YES" else "LOST"}
    )

    return render(request, "lostfound_detail.html", {
        "lf": lf,
        "service": service,
        "is_owner": is_owner,
        "my_type_label": my_type_label,
        "opposite_label": opposite_label,
        "matches": matches[:15],
        "lost_items": lost_items,
        "found_items": found_items,
        "status_form": status_form,
    })


@login_required
@never_cache
def lostfound_edit_status(request, item_id):
    """Owner-only edit: can only flip between LOST and FOUND."""
    profile = getattr(request.user, "commute_profile", None)
    if not profile:
        messages.error(request, "No CommuteUser profile found.")
        return redirect("landing")

    lf = get_object_or_404(LostFound, item_id=item_id)

    if lf.reporter_contact != profile.phone:
        messages.error(request, "You can edit only your own report.")
        return redirect("lostfound_detail", item_id=item_id)

    eligible_ids = {s.service_id for s in _user_completed_services(profile)}
    if lf.service_id_id not in eligible_ids:
        messages.error(request, "You can edit reports only for your completed services.")
        return redirect("lostfound_page")

    if request.method != "POST":
        return redirect("lostfound_detail", item_id=item_id)

    form = LostFoundStatusForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Invalid update.")
        return redirect("lostfound_detail", item_id=item_id)

    status_type = form.cleaned_data["status_type"]
    lost_v, found_v = _lf_flags(status_type)
    lf.lost = lost_v
    lf.found = found_v
    lf.save(update_fields=["lost", "found"])
    messages.success(request, "Report status updated.")
    return redirect("lostfound_detail", item_id=item_id)



# =========================================================
# Announcements (Public) + Admin Panel
# =========================================================

from functools import wraps
from django.db.models import Q

from .models import Announcement, AnnouncementSeen
from .forms import (
    AdminFeedbackStatusForm,
    AdminNotifyForm,
    AdminDriverForm,
    AdminAnnouncementForm,
)


def _is_admin_request(request) -> bool:
    profile = getattr(request.user, "commute_profile", None)
    return bool(
        getattr(request.user, "is_superuser", False)
        or getattr(request.user, "is_staff", False)
        or (profile and getattr(profile, "is_admin", False))
    )


def admin_required(view_func):
    'Allow only admins (CommuteUser.is_admin or Django staff/superuser).'

    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not _is_admin_request(request):
            messages.error(request, "Admin access only.")
            return redirect("landing")
        return view_func(request, *args, **kwargs)

    return _wrapped


@login_required
def announcements_public(request):
    'Show active transport announcements to all authenticated users.'
    audience = (request.GET.get("audience") or "All").strip()

    qs = Announcement.objects.filter(is_active=True).order_by("-created_at", "-announcement_id")

    # Filter rule:
    # - If user selects Bus/Carpool -> show announcements for that audience + All
    # - If selects All -> show all active announcements
    if audience and audience != Announcement.AUDIENCE_ALL:
        qs = qs.filter(Q(audience=Announcement.AUDIENCE_ALL) | Q(audience=audience))

    announcements = list(qs)

    # Mark displayed announcements as seen for this user (for the unseen badge count).
    try:
        AnnouncementSeen.objects.bulk_create(
            [AnnouncementSeen(user=request.user, announcement=a) for a in announcements],
            ignore_conflicts=True,
        )
    except Exception:
        pass

    return render(request, "announcements_public.html", {
        "announcements": announcements,
        "audience": audience or Announcement.AUDIENCE_ALL,
        "audience_options": [
            (Announcement.AUDIENCE_ALL, "All"),
            (Announcement.AUDIENCE_BUS, "Bus"),
            (Announcement.AUDIENCE_CARPOOL, "Carpool"),
        ],
    })


# -----------------------------
# Admin Dashboard
# -----------------------------


@admin_required
def admin_dashboard(request):
    fb_total = Feedback.objects.count()
    fb_pending = Feedback.objects.filter(status="Pending").count()
    fb_under = Feedback.objects.filter(status="Under Review").count()

    lf_total = LostFound.objects.count()
    inc_total = Incident.objects.count()

    ann_active = Announcement.objects.filter(is_active=True).count()

    return render(request, "admin_dashboard.html", {
        "fb_total": fb_total,
        "fb_pending": fb_pending,
        "fb_under": fb_under,
        "lf_total": lf_total,
        "inc_total": inc_total,
        "ann_active": ann_active,
    })


# -----------------------------
# Admin: Feedback
# -----------------------------


@admin_required
def admin_feedback_list(request):
    status = (request.GET.get("status") or "").strip()
    q = (request.GET.get("q") or "").strip()

    qs = Feedback.objects.select_related("user", "service_id").order_by("-feedback_id")

    if status:
        qs = qs.filter(status=status)

    if q:
        qs = qs.filter(
            Q(comment__icontains=q)
            | Q(category__icontains=q)
            | Q(user__name__icontains=q)
            | Q(user__user_id__icontains=q)
            | Q(service_id__route_name__icontains=q)
        )

    return render(request, "admin_feedback_list.html", {
        "rows": list(qs[:500]),
        "status": status,
        "q": q,
        "status_choices": [c[0] for c in AdminFeedbackStatusForm.base_fields["status"].choices],
    })


@admin_required
def admin_feedback_detail(request, feedback_id: int):
    fb = get_object_or_404(Feedback.objects.select_related("user", "service_id"), feedback_id=feedback_id)

    if request.method == "POST":
        form = AdminFeedbackStatusForm(request.POST)
        if form.is_valid():
            new_status = form.cleaned_data["status"]
            note = (form.cleaned_data.get("notify_message") or "").strip()

            fb.status = new_status
            fb.save(update_fields=["status"])

            # Notify (best effort)
            recipient = getattr(getattr(fb.user, "auth_user", None), "__class__", None) and getattr(fb.user, "auth_user", None)
            if recipient:
                msg = note or f"Your feedback status has been updated to: {new_status}."
                _notify(recipient, Notification.TYPE_ADMIN, msg, link_url="/feedback/")

            messages.success(request, "Feedback status updated.")
            return redirect("admin_feedback_detail", feedback_id=fb.feedback_id)
        messages.error(request, "Please fix the errors below.")
    else:
        form = AdminFeedbackStatusForm(initial={"status": fb.status})

    return render(request, "admin_feedback_detail.html", {
        "fb": fb,
        "service": fb.service_id,
        "form": form,
    })


# -----------------------------
# Admin: Lost & Found
# -----------------------------


@admin_required
def admin_lostfound_list(request):
    service_id = (request.GET.get("service_id") or "").strip()
    kind = (request.GET.get("kind") or "").strip().upper()  # LOST/FOUND
    q = (request.GET.get("q") or "").strip()

    qs = LostFound.objects.select_related("service_id").order_by("-date_reported", "-item_id")

    if service_id.isdigit():
        qs = qs.filter(service_id_id=int(service_id))

    if kind == "LOST":
        qs = qs.filter(lost="YES")
    elif kind == "FOUND":
        qs = qs.filter(found="YES")

    if q:
        qs = qs.filter(
            Q(item_name__icontains=q)
            | Q(item_details__icontains=q)
            | Q(reporter_name__icontains=q)
            | Q(reporter_contact__icontains=q)
            | Q(service_id__route_name__icontains=q)
        )

    services = list(Service.objects.filter(service_type__in=["bracu_transport", "carpool"]).order_by("route_name").values_list("service_id", "route_name"))

    return render(request, "admin_lostfound_list.html", {
        "rows": list(qs[:700]),
        "services": services,
        "service_id": service_id,
        "kind": kind,
        "q": q,
    })


@admin_required
def admin_lostfound_notify(request, item_id: int):
    lf = get_object_or_404(LostFound.objects.select_related("service_id"), item_id=item_id)

    if request.method != "POST":
        return redirect("admin_lostfound_list")

    form = AdminNotifyForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Invalid message.")
        return redirect("admin_lostfound_list")

    msg = (form.cleaned_data["message"] or "").strip()

    # Map report phone -> CommuteUser -> auth_user
    cu = CommuteUser.objects.filter(phone=lf.reporter_contact).select_related("auth_user").first()
    if cu and cu.auth_user:
        _notify(cu.auth_user, Notification.TYPE_ADMIN, msg, link_url="/lostfound/")
        messages.success(request, "Notification sent to user.")
    else:
        messages.error(request, "Could not map reporter to a user account. No notification sent.")

    return redirect("admin_lostfound_list")


# -----------------------------
# Admin: Incident Reports
# -----------------------------


@admin_required
def admin_incident_list(request):
    service_id = (request.GET.get("service_id") or "").strip()
    status = (request.GET.get("status") or "").strip()
    q = (request.GET.get("q") or "").strip()

    qs = Incident.objects.select_related("service").order_by("-incident_id")

    if service_id.isdigit():
        qs = qs.filter(service_id=int(service_id))

    if status:
        qs = qs.filter(status=status)

    if q:
        qs = qs.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(reporter_name__icontains=q)
            | Q(reporter_contact__icontains=q)
            | Q(service__route_name__icontains=q)
        )

    services = list(Service.objects.filter(service_type__in=["bracu_transport", "carpool"]).order_by("route_name").values_list("service_id", "route_name"))

    return render(request, "admin_incident_list.html", {
        "rows": list(qs[:700]),
        "services": services,
        "service_id": service_id,
        "status": status,
        "q": q,
        "status_choices": ["Pending", "Under Review", "Resolved", "Dismissed"],
    })


@admin_required
def admin_incident_notify(request, incident_id: int):
    inc = get_object_or_404(Incident.objects.select_related("service"), incident_id=incident_id)

    if request.method != "POST":
        return redirect("admin_incident_list")

    form = AdminNotifyForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Invalid message.")
        return redirect("admin_incident_list")

    msg = (form.cleaned_data["message"] or "").strip()

    cu = CommuteUser.objects.filter(phone=inc.reporter_contact).select_related("auth_user").first()
    if cu and cu.auth_user:
        _notify(cu.auth_user, Notification.TYPE_ADMIN, msg, link_url="/feedback/")
        messages.success(request, "Notification sent to user.")
    else:
        messages.error(request, "Could not map reporter to a user account. No notification sent.")

    return redirect("admin_incident_list")


# -----------------------------
# Admin: Driver Management
# -----------------------------


def _admin_service_choices():
    qs = Service.objects.filter(service_type="bracu_transport").order_by("route_name", "service_id")
    return [(str(s.service_id), f"{s.route_name} (#{s.service_id})") for s in qs]


@admin_required
def admin_driver_list(request):
    q = (request.GET.get("q") or "").strip()

    qs = Driver.objects.select_related("service").order_by("service_id", "name")
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(phone__icontains=q) | Q(license_no__icontains=q) | Q(service__route_name__icontains=q))

    return render(request, "admin_driver_list.html", {
        "rows": list(qs[:800]),
        "q": q,
    })


@admin_required
def admin_driver_create(request):
    service_choices = _admin_service_choices()

    if request.method == "POST":
        form = AdminDriverForm(request.POST, service_choices=service_choices)
        if form.is_valid():
            license_no = (form.cleaned_data["license_no"] or "").strip()
            name = (form.cleaned_data["name"] or "").strip()
            phone = (form.cleaned_data["phone"] or "").strip()
            schedule = (form.cleaned_data["schedule"] or "").strip()
            service_id = int(form.cleaned_data["service_id"])

            try:
                Driver.objects.create(
                    license_no=license_no,
                    name=name,
                    phone=phone,
                    schedule=schedule,
                    service_id=service_id,
                )
                messages.success(request, "Driver added.")
                return redirect("admin_driver_list")
            except Exception as e:
                messages.error(request, "Could not add driver. Please check the license number and try again.")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = AdminDriverForm(service_choices=service_choices)

    return render(request, "admin_driver_form.html", {
        "form": form,
        "mode": "create",
    })


@admin_required
def admin_driver_edit(request, license_no: str):
    d = get_object_or_404(Driver.objects.select_related("service"), license_no=license_no)
    service_choices = _admin_service_choices()

    if request.method == "POST":
        form = AdminDriverForm(request.POST, service_choices=service_choices)
        if form.is_valid():
            d.name = (form.cleaned_data["name"] or "").strip()
            d.phone = (form.cleaned_data["phone"] or "").strip()
            d.schedule = (form.cleaned_data["schedule"] or "").strip()
            d.service_id = int(form.cleaned_data["service_id"])
            d.save(update_fields=["name", "phone", "schedule", "service_id"])
            messages.success(request, "Driver updated.")
            return redirect("admin_driver_list")
        messages.error(request, "Please fix the errors below.")
    else:
        form = AdminDriverForm(
            initial={
                "license_no": d.license_no,
                "name": d.name,
                "phone": d.phone,
                "schedule": d.schedule,
                "service_id": str(d.service_id_id),
            },
            service_choices=service_choices,
        )

    return render(request, "admin_driver_form.html", {
        "form": form,
        "mode": "edit",
        "driver": d,
    })


# -----------------------------
# Admin: Announcements
# -----------------------------


@admin_required
def admin_announcement_list(request):
    q = (request.GET.get("q") or "").strip()

    qs = Announcement.objects.select_related("created_by").order_by("-created_at", "-announcement_id")
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(body__icontains=q))

    return render(request, "admin_announcement_list.html", {
        "rows": list(qs[:500]),
        "q": q,
    })


@admin_required
def admin_announcement_create(request):
    if request.method == "POST":
        form = AdminAnnouncementForm(request.POST)
        if form.is_valid():
            Announcement.objects.create(
                title=(form.cleaned_data["title"] or "").strip(),
                body=(form.cleaned_data["body"] or "").strip(),
                audience=form.cleaned_data["audience"],
                is_active=bool(form.cleaned_data.get("is_active")),
                created_by=request.user,
                created_at=timezone.now(),
            )
            messages.success(request, "Announcement published.")
            return redirect("admin_announcement_list")
        messages.error(request, "Please fix the errors below.")
    else:
        form = AdminAnnouncementForm(initial={"is_active": True})

    return render(request, "admin_announcement_form.html", {
        "form": form,
        "mode": "create",
    })


@admin_required
def admin_announcement_edit(request, announcement_id: int):
    a = get_object_or_404(Announcement, announcement_id=announcement_id)

    if request.method == "POST":
        form = AdminAnnouncementForm(request.POST)
        if form.is_valid():
            a.title = (form.cleaned_data["title"] or "").strip()
            a.body = (form.cleaned_data["body"] or "").strip()
            a.audience = form.cleaned_data["audience"]
            a.is_active = bool(form.cleaned_data.get("is_active"))
            a.save(update_fields=["title", "body", "audience", "is_active"])
            messages.success(request, "Announcement updated.")
            return redirect("admin_announcement_list")
        messages.error(request, "Please fix the errors below.")
    else:
        form = AdminAnnouncementForm(initial={
            "title": a.title,
            "body": a.body,
            "audience": a.audience,
            "is_active": a.is_active,
        })

    return render(request, "admin_announcement_form.html", {
        "form": form,
        "mode": "edit",
        "announcement": a,
    })
