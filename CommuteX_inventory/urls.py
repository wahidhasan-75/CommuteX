from django.urls import path
from . import views

urlpatterns = [
    path("", views.landing, name="landing"),
    path("login/", views.login_view, name="login"),
    path("signup/", views.signup_view, name="signup"),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile_view, name="profile"),
    path("services/", views.service_list, name="service_list"),
    path("booking/", views.booking_page, name="booking_page"),
    path("api/booked-seats/", views.booked_seats_api, name="booked_seats_api"),
    path("api/booking/create/", views.create_booking, name="create_booking"),
    path("api/booking/<int:booking_id>/cancel/", views.cancel_booking, name="cancel_booking"),
    path("booking/ticket/<int:booking_id>/", views.booking_ticket, name="booking_ticket"),

    # Car Pool
    path("carpool/", views.carpool_home, name="carpool_home"),
    path("carpool/create/", views.carpool_create, name="carpool_create"),
    path("carpool/<int:service_id>/cancel/", views.carpool_cancel, name="carpool_cancel"),
    path("carpool/join/", views.carpool_join, name="carpool_join"),
    path("carpool/join/<int:service_id>/confirm/", views.carpool_join_confirm, name="carpool_join_confirm"),
    path("carpool/pool/<int:service_id>/", views.carpool_pool_detail, name="carpool_pool_detail"),
    path("carpool/pool/<int:service_id>/creator/", views.carpool_creator_profile, name="carpool_creator_profile"),
    
    
    path("feedback/", views.feedback_page, name="feedback_page"),
    path("feedback/service/<int:service_id>/", views.feedback_create, name="feedback_create"),
    path("feedback/view/<int:feedback_id>/", views.feedback_detail, name="feedback_detail"),
    path("feedback/incident/<int:service_id>/", views.incident_create, name="incident_create"),

    # Lost & Found
    path("lostfound/", views.lostfound_page, name="lostfound_page"),
    path("lostfound/service/<int:service_id>/", views.lostfound_create, name="lostfound_create"),
    path("lostfound/view/<int:item_id>/", views.lostfound_detail, name="lostfound_detail"),
    path("lostfound/edit/<int:item_id>/", views.lostfound_edit_status, name="lostfound_edit_status"),

    # Public Transport
    path("public-transport/", views.public_transport_home, name="public_transport_home"),
    path("public-transport/bus/", views.public_bus_list, name="public_bus_list"),
    path("public-transport/metro/", views.public_metro_list, name="public_metro_list"),

    # Announcements
    path("announcements/", views.announcements_public, name="announcements_public"),

    # Admin Panel
    path("admin-panel/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-panel/feedback/", views.admin_feedback_list, name="admin_feedback_list"),
    path("admin-panel/feedback/<int:feedback_id>/", views.admin_feedback_detail, name="admin_feedback_detail"),
    path("admin-panel/lostfound/", views.admin_lostfound_list, name="admin_lostfound_list"),
    path("admin-panel/lostfound/<int:item_id>/notify/", views.admin_lostfound_notify, name="admin_lostfound_notify"),
    path("admin-panel/incidents/", views.admin_incident_list, name="admin_incident_list"),
    path("admin-panel/incidents/<int:incident_id>/notify/", views.admin_incident_notify, name="admin_incident_notify"),
    path("admin-panel/drivers/", views.admin_driver_list, name="admin_driver_list"),
    path("admin-panel/drivers/new/", views.admin_driver_create, name="admin_driver_create"),
    path("admin-panel/drivers/<str:license_no>/edit/", views.admin_driver_edit, name="admin_driver_edit"),
    path("admin-panel/announcements/", views.admin_announcement_list, name="admin_announcement_list"),
    path("admin-panel/announcements/new/", views.admin_announcement_create, name="admin_announcement_create"),
    path("admin-panel/announcements/<int:announcement_id>/edit/", views.admin_announcement_edit, name="admin_announcement_edit"),

    # Notifications
    path("notifications/", views.notifications_all, name="notifications_all"),
    path("notifications/<int:notif_id>/open/", views.notifications_open, name="notifications_open"),
    path("notifications/mark-all-read/", views.notifications_mark_all_read, name="notifications_mark_all_read"),
    path("notifications/<int:notif_id>/mark-read/", views.notifications_mark_one_read, name="notifications_mark_one_read"),
    
]
