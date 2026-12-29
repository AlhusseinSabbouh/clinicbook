from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token

from clinic import views

urlpatterns = [
    path("login/", obtain_auth_token),
    path("me/", views.MeView.as_view()),
    path("doctors/", views.DoctorListView.as_view()),
    path("doctors/<int:doctor_id>/slots/", views.FreeSlotsView.as_view()),
    path("doctors/<int:doctor_id>/report/", views.DoctorReportView.as_view()),
    path("appointments/", views.AppointmentListView.as_view()),
    path("appointments/<int:appointment_id>/cancel/", views.CancelAppointmentView.as_view()),
    path("schedule/", views.ScheduleView.as_view()),
]
