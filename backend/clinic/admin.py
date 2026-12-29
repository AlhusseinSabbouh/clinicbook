from django.contrib import admin

from clinic.models import Appointment, Doctor, Patient, Schedule


class ScheduleInline(admin.TabularInline):
    model = Schedule
    extra = 0


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ["name", "specialty", "is_active", "user"]
    list_filter = ["specialty", "is_active"]
    inlines = [ScheduleInline]


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ["user", "phone", "date_of_birth"]


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ["start", "doctor", "patient", "visit_type", "status"]
    list_filter = ["status", "doctor"]
    date_hierarchy = "start"
