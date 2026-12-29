from rest_framework import serializers

from clinic.models import Appointment, Doctor


class DoctorSerializer(serializers.ModelSerializer):
    specialty_label = serializers.CharField(source="get_specialty_display", read_only=True)

    class Meta:
        model = Doctor
        fields = ["id", "name", "specialty", "specialty_label", "bio"]


class SlotQuerySerializer(serializers.Serializer):
    date = serializers.DateField()
    visit_type = serializers.ChoiceField(choices=Appointment.VisitType.choices)


class BookingSerializer(serializers.Serializer):
    doctor = serializers.PrimaryKeyRelatedField(queryset=Doctor.objects.filter(is_active=True))
    visit_type = serializers.ChoiceField(choices=Appointment.VisitType.choices)
    start = serializers.DateTimeField()
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True)


class AppointmentSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source="doctor.name", read_only=True)
    visit_type_label = serializers.CharField(source="get_visit_type_display", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Appointment
        fields = [
            "id",
            "doctor",
            "doctor_name",
            "visit_type",
            "visit_type_label",
            "start",
            "end",
            "status",
            "status_label",
            "reason",
        ]


class DoctorAppointmentSerializer(serializers.ModelSerializer):
    """What a doctor sees: the visit and the patient's name, but no contact details."""

    patient_name = serializers.CharField(source="patient", read_only=True)
    visit_type_label = serializers.CharField(source="get_visit_type_display", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Appointment
        fields = [
            "id",
            "patient_name",
            "visit_type",
            "visit_type_label",
            "start",
            "end",
            "status",
            "status_label",
            "reason",
        ]
