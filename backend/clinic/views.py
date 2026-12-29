from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_date
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from clinic import reports, services
from clinic.models import Appointment, Doctor
from clinic.permissions import IsDoctor, IsPatient
from clinic.serializers import (
    AppointmentSerializer,
    BookingSerializer,
    DoctorAppointmentSerializer,
    DoctorSerializer,
    SlotQuerySerializer,
)


class MeView(APIView):
    def get(self, request):
        user = request.user
        return Response(
            {
                "username": user.username,
                "name": user.get_full_name() or user.username,
                "is_staff": user.is_staff,
                "is_patient": hasattr(user, "patient"),
                "is_doctor": hasattr(user, "doctor"),
            }
        )


class DoctorListView(generics.ListAPIView):
    serializer_class = DoctorSerializer
    queryset = Doctor.objects.filter(is_active=True)


class FreeSlotsView(APIView):
    def get(self, request, doctor_id):
        doctor = get_object_or_404(Doctor, pk=doctor_id, is_active=True)
        query = SlotQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        slots = services.get_free_slots(
            doctor, query.validated_data["date"], query.validated_data["visit_type"]
        )
        return Response({"slots": [slot.isoformat() for slot in slots]})


class AppointmentListView(APIView):
    permission_classes = [IsPatient]

    def get(self, request):
        appointments = Appointment.objects.filter(patient=request.user.patient).select_related(
            "doctor"
        )
        return Response(AppointmentSerializer(appointments, many=True).data)

    def post(self, request):
        form = BookingSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        appointment = services.book_appointment(patient=request.user.patient, **form.validated_data)
        return Response(AppointmentSerializer(appointment).data, status=status.HTTP_201_CREATED)


class CancelAppointmentView(APIView):
    permission_classes = [IsPatient]

    def post(self, request, appointment_id):
        appointment = get_object_or_404(
            Appointment, pk=appointment_id, patient=request.user.patient
        )
        services.cancel_appointment(appointment)
        return Response(AppointmentSerializer(appointment).data)


class ScheduleView(APIView):
    """The appointments of the signed-in doctor."""

    permission_classes = [IsDoctor]

    def get(self, request):
        appointments = Appointment.objects.filter(doctor=request.user.doctor).select_related(
            "patient__user"
        )
        return Response(DoctorAppointmentSerializer(appointments, many=True).data)


class DoctorReportView(APIView):
    """Staff only: ?period=day|week&date=YYYY-MM-DD"""

    permission_classes = [IsAdminUser]

    def get(self, request, doctor_id):
        doctor = get_object_or_404(Doctor, pk=doctor_id)
        try:
            day = parse_date(request.query_params.get("date", ""))
        except ValueError:
            day = None
        if day is None:
            raise ValidationError({"date": "Use the format YYYY-MM-DD."})
        period = request.query_params.get("period", "day")
        if period == "day":
            return Response(reports.day_report(doctor, day))
        if period == "week":
            return Response(reports.week_report(doctor, day))
        raise ValidationError({"period": "Use 'day' or 'week'."})
