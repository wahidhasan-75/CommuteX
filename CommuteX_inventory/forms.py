from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction
from .models import CommuteUser

class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)

    user_id = forms.CharField(max_length=8, required=True)
    name = forms.CharField(max_length=100, required=True)
    phone = forms.CharField(max_length=11, required=True)
    date_of_birth = forms.DateField(required=True, widget=forms.DateInput(attrs={"type": "date"}))
    gender = forms.CharField(max_length=10, required=True)
    street = forms.CharField(max_length=100, required=True)
    area = forms.CharField(max_length=50, required=True)
    city = forms.CharField(max_length=50, required=True)

    class Meta:
        model = User
        fields = (
            "username", "email", "password1", "password2",
            "user_id", "name", "phone", "date_of_birth", "gender",
            "street", "area", "city",
        )

    def clean_user_id(self):
        value = (self.cleaned_data.get("user_id") or "").strip()
        if value and CommuteUser.objects.filter(user_id=value).exists():
            raise forms.ValidationError("This ID is already in use.")
        return value

    def clean_phone(self):
        value = (self.cleaned_data.get("phone") or "").strip()
        if value and CommuteUser.objects.filter(phone=value).exists():
            raise forms.ValidationError("This phone number is already in use.")
        return value

    def clean_email(self):
        # commute_user.email is UNIQUE in the provided DB schema.
        value = (self.cleaned_data.get("email") or "").strip()
        if value and CommuteUser.objects.filter(email=value).exists():
            raise forms.ValidationError("This email is already in use.")
        return value

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()

        CommuteUser.objects.create(
            auth_user=user,
            user_id=self.cleaned_data["user_id"],
            name=self.cleaned_data["name"],
            phone=self.cleaned_data["phone"],
            date_of_birth=self.cleaned_data["date_of_birth"],
            email=self.cleaned_data["email"],
            gender=self.cleaned_data["gender"],
            street=self.cleaned_data["street"],
            area=self.cleaned_data["area"],
            city=self.cleaned_data["city"],
            is_admin=False,
            verification_status="Pending",
        )
        return user


from django import forms


BUS_CATEGORIES = [
    ("Bus arrived late", "Bus arrived late"),
    ("Bus departed early", "Bus departed early"),
    ("Seat not honored", "Seat not honored"),
    ("Overcrowded bus", "Overcrowded bus"),
    ("Poor bus condition", "Poor bus condition"),
    ("AC / ventilation issue", "AC / ventilation issue"),
    ("Driver behavior issue", "Driver behavior issue"),
    ("Pickup or drop-off issue", "Pickup or drop-off issue"),
    ("Schedule mismatch", "Schedule mismatch"),
]


CARPOOL_CATEGORIES = [
    ("Route mismatch", "Route mismatch"),
    ("Timing mismatch", "Timing mismatch"),
    ("Vehicle condition", "Vehicle condition"),
    ("Carpool partner behavior", "Carpool partner behavior"),
    ("Safety concern", "Safety concern"),
    ("Cost sharing issue", "Cost sharing issue"),
    ("Communication problem", "Communication problem"),
    ("Smooth ride (positive)", "Smooth ride (positive)"),
]


class FeedbackForm(forms.Form):
    ratings = forms.ChoiceField(
        # Descending order to support star-rating UI (row-reverse highlight pattern)
        choices=[(i, str(i)) for i in range(5, 0, -1)],
        widget=forms.RadioSelect,
        required=True,
    )

    category = forms.MultipleChoiceField(
        choices=[],
        widget=forms.CheckboxSelectMultiple,
        required=True,
    )

    comment = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            "rows": 4,
            "placeholder": "Optional: add details to help us improve...",
        }),
    )

    def __init__(self, *args, service_kind=None, **kwargs):
        super().__init__(*args, **kwargs)
        if service_kind == "CARPOOL":
            self.fields["category"].choices = CARPOOL_CATEGORIES
        else:
            # default to bus
            self.fields["category"].choices = BUS_CATEGORIES


LOSTFOUND_LOCATION_CHOICES = [
    ("Pickup", "Pickup"),
    ("Drop-off", "Drop-off"),
    ("Route", "Route"),
]

LOSTFOUND_TYPE_CHOICES = [
    ("LOST", "Lost Item"),
    ("FOUND", "Found Item"),
]


class LostFoundReportForm(forms.Form):
    report_type = forms.ChoiceField(
        choices=LOSTFOUND_TYPE_CHOICES,
        widget=forms.RadioSelect,
        required=True,
    )

    item_name = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "e.g., Wallet, ID card, Umbrella"}),
    )

    item_details = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "Describe the item (color, brand, unique marks, etc.)"}),
    )

    location_reported = forms.ChoiceField(
        choices=LOSTFOUND_LOCATION_CHOICES,
        required=True,
    )

    reporter_contact = forms.CharField(
        max_length=11,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "Your phone number"}),
    )

    def __init__(self, *args, reporter_contact_initial=None, **kwargs):
        super().__init__(*args, **kwargs)
        if reporter_contact_initial and not self.is_bound:
            self.fields["reporter_contact"].initial = reporter_contact_initial
        self.fields["reporter_contact"].widget.attrs["readonly"] = "readonly"


class LostFoundStatusForm(forms.Form):
    status_type = forms.ChoiceField(
        choices=LOSTFOUND_TYPE_CHOICES,
        widget=forms.RadioSelect,
        required=True,
    )


# -----------------------------
# Incident Reporting (service-bound)
# -----------------------------

INCIDENT_NATURE_CHOICES = [
    ("Positive", "Positive"),
    ("Negative", "Negative"),
]

INCIDENT_BUS_CATEGORIES = [
    ("Safety", "Safety"),
    ("Driver / Staff behavior", "Driver / Staff behavior"),
    ("Cleanliness", "Cleanliness"),
    ("Timeliness", "Timeliness"),
    ("Vehicle condition", "Vehicle condition"),
    ("Pickup / drop-off issue", "Pickup / drop-off issue"),
    ("Other", "Other"),
]

INCIDENT_CARPOOL_CATEGORIES = [
    ("Safety", "Safety"),
    ("Partner behavior", "Partner behavior"),
    ("Communication", "Communication"),
    ("Route / timing mismatch", "Route / timing mismatch"),
    ("Vehicle condition", "Vehicle condition"),
    ("Payment / cost sharing", "Payment / cost sharing"),
    ("Other", "Other"),
]


class IncidentReportForm(forms.Form):
    nature = forms.ChoiceField(
        choices=INCIDENT_NATURE_CHOICES,
        required=True,
        widget=forms.RadioSelect,
    )

    category = forms.ChoiceField(
        choices=[],
        required=True,
    )

    description = forms.CharField(
        required=True,
        max_length=255,
        widget=forms.Textarea(attrs={
            "rows": 5,
            "placeholder": "Describe what happened (what, when, where). Avoid sensitive personal data.",
        }),
    )

    def __init__(self, *args, service_kind=None, **kwargs):
        super().__init__(*args, **kwargs)
        if service_kind == "CARPOOL":
            self.fields["category"].choices = INCIDENT_CARPOOL_CATEGORIES
        else:
            self.fields["category"].choices = INCIDENT_BUS_CATEGORIES

        # Light widget styling hooks (templates may override).
        self.fields["nature"].widget.attrs.update({"class": "input"})
        self.fields["category"].widget.attrs.update({"class": "input"})
        self.fields["description"].widget.attrs.update({"class": "input"})


# -----------------------------
# Admin Panel Forms
# -----------------------------

ADMIN_FEEDBACK_STATUS_CHOICES = [
    ("Pending", "Pending"),
    ("Under Review", "Under Review"),
    ("Resolved", "Resolved"),
    ("Dismissed", "Dismissed"),
]


class AdminFeedbackStatusForm(forms.Form):
    status = forms.ChoiceField(choices=ADMIN_FEEDBACK_STATUS_CHOICES, required=True)
    notify_message = forms.CharField(
        required=False,
        max_length=255,
        widget=forms.Textarea(attrs={
            "rows": 3,
            "placeholder": "Optional: add a short note for the user (will be sent as a notification).",
        }),
    )


class AdminNotifyForm(forms.Form):
    message = forms.CharField(
        required=True,
        max_length=255,
        widget=forms.Textarea(attrs={
            "rows": 3,
            "placeholder": "Write a short follow-up for the user...",
        }),
    )


class AdminDriverForm(forms.Form):
    license_no = forms.CharField(max_length=20, required=True)
    name = forms.CharField(max_length=100, required=True)
    phone = forms.CharField(max_length=11, required=True)
    schedule = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "e.g., 07:00 AM, 05:30 PM"}),
    )

    service_id = forms.ChoiceField(choices=[], required=True)

    def __init__(self, *args, service_choices=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["service_id"].choices = service_choices or []


class AdminAnnouncementForm(forms.Form):
    title = forms.CharField(max_length=120, required=True)
    body = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "Write the announcement..."}),
    )

    audience = forms.ChoiceField(
        choices=[
            ("All", "All"),
            ("Bus", "Bus"),
            ("Carpool", "Carpool"),
        ],
        required=True,
    )

    is_active = forms.BooleanField(required=False, initial=True)
