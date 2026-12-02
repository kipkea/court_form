from rest_framework import serializers
from .models import (
    FormCategory, FormType, FieldSuggestion,
    VehicleType, Vehicle, Driver,
    FormSubmission, FormApproval, VehicleTrip, FuelLog
)


class FormCategorySerializer(serializers.ModelSerializer):
    forms_count = serializers.SerializerMethodField()

    class Meta:
        model = FormCategory
        fields = ['id', 'code', 'name', 'icon', 'description', 'sort_order', 'is_active', 'forms_count']

    def get_forms_count(self, obj):
        return obj.forms.filter(is_active=True).count()


class FormTypeListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_code = serializers.CharField(source='category.code', read_only=True)

    class Meta:
        model = FormType
        fields = [
            'id', 'code', 'name', 'category', 'category_name', 'category_code',
            'description', 'paper_preset', 'width_mm', 'height_mm', 'orientation',
            'requires_approval', 'requires_witnesses', 'is_vehicle_form', 'sort_order', 'is_active',
            'created_at', 'updated_at'
        ]


class FormTypeDetailSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = FormType
        fields = [
            'id', 'code', 'name', 'category', 'category_name', 'description',
            'paper_preset', 'width_mm', 'height_mm', 'orientation',
            'fields_schema', 'layout_json', 'requires_approval', 'requires_witnesses', 'is_vehicle_form',
            'sort_order', 'is_active', 'created_at', 'updated_at'
        ]


class FieldSuggestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FieldSuggestion
        fields = ['id', 'form_code', 'field_name', 'value', 'usage_count', 'last_used_at']


class VehicleTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleType
        fields = ['id', 'code', 'name', 'icon', 'sort_order', 'is_active']


class VehicleSerializer(serializers.ModelSerializer):
    vehicle_type_name = serializers.CharField(source='vehicle_type.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Vehicle
        fields = [
            'id', 'code', 'license_plate', 'vehicle_type', 'vehicle_type_name',
            'brand', 'model', 'color', 'fuel_type', 'current_mileage',
            'status', 'status_display', 'notes', 'is_active'
        ]


class DriverSerializer(serializers.ModelSerializer):
    class Meta:
        model = Driver
        fields = ['id', 'code', 'full_name', 'phone_number', 'is_active']


class FormApprovalSerializer(serializers.ModelSerializer):
    assigned_vehicle_plate = serializers.CharField(source='assigned_vehicle.license_plate', read_only=True)
    assigned_driver_name = serializers.CharField(source='assigned_driver.full_name', read_only=True)
    step_display = serializers.CharField(source='get_step_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = FormApproval
        fields = [
            'id', 'step', 'step_display', 'approver_name', 'approver_position',
            'approver_role', 'status', 'status_display', 'comment',
            'assigned_vehicle', 'assigned_vehicle_plate',
            'assigned_driver', 'assigned_driver_name',
            'action_at', 'created_at'
        ]


class VehicleTripSerializer(serializers.ModelSerializer):
    vehicle_plate = serializers.CharField(source='vehicle.license_plate', read_only=True)
    driver_name = serializers.CharField(source='driver.full_name', read_only=True)

    class Meta:
        model = VehicleTrip
        fields = [
            'id', 'submission', 'vehicle', 'vehicle_plate', 'driver', 'driver_name',
            'start_mileage', 'end_mileage', 'total_distance',
            'actual_departure_time', 'actual_return_time', 'route_summary',
            'certified_by_driver', 'certified_by_requester', 'notes',
            'is_completed', 'created_at', 'updated_at'
        ]


class FuelLogSerializer(serializers.ModelSerializer):
    vehicle_plate = serializers.CharField(source='vehicle.license_plate', read_only=True)

    class Meta:
        model = FuelLog
        fields = [
            'id', 'trip', 'vehicle', 'vehicle_plate', 'fill_date', 'station_name',
            'fuel_type', 'liters', 'amount_baht', 'receipt_number',
            'mileage_at_fill', 'created_at'
        ]


class FormSubmissionListSerializer(serializers.ModelSerializer):
    form_type_name = serializers.CharField(source='form_type.name', read_only=True)
    form_type_code = serializers.CharField(source='form_type.code', read_only=True)
    is_vehicle_form = serializers.BooleanField(source='form_type.is_vehicle_form', read_only=True)
    requires_witnesses = serializers.BooleanField(source='form_type.requires_witnesses', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    assigned_vehicle_plate = serializers.CharField(source='vehicle.license_plate', read_only=True)
    assigned_driver_name = serializers.CharField(source='driver.full_name', read_only=True)
    witness_1_approved = serializers.SerializerMethodField()
    witness_2_approved = serializers.SerializerMethodField()

    class Meta:
        model = FormSubmission
        fields = [
            'id', 'submission_no', 'form_type', 'form_type_name', 'form_type_code',
            'is_vehicle_form', 'requires_witnesses',
            'requester_name', 'requester_position', 'requester_department',
            'status', 'status_display', 'is_out_of_jurisdiction',
            'vehicle', 'assigned_vehicle_plate', 'driver', 'assigned_driver_name',
            'witness_1', 'witness_1_name', 'witness_1_approved',
            'witness_2', 'witness_2_name', 'witness_2_approved',
            'departure_time', 'return_time', 'destination_summary',
            'purpose_summary', 'passenger_count', 'created_at'
        ]

    def get_witness_1_approved(self, obj):
        return obj.approvals.filter(step='WITNESS_1', status='APPROVED').exists()

    def get_witness_2_approved(self, obj):
        return obj.approvals.filter(step='WITNESS_2', status='APPROVED').exists()


class FormSubmissionDetailSerializer(serializers.ModelSerializer):
    form_type_name = serializers.CharField(source='form_type.name', read_only=True)
    form_type_code = serializers.CharField(source='form_type.code', read_only=True)
    is_vehicle_form = serializers.BooleanField(source='form_type.is_vehicle_form', read_only=True)
    requires_witnesses = serializers.BooleanField(source='form_type.requires_witnesses', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    approvals = FormApprovalSerializer(many=True, read_only=True)
    trip = VehicleTripSerializer(read_only=True)
    assigned_vehicle_plate = serializers.CharField(source='vehicle.license_plate', read_only=True)
    assigned_driver_name = serializers.CharField(source='driver.full_name', read_only=True)
    witness_1_approved = serializers.SerializerMethodField()
    witness_2_approved = serializers.SerializerMethodField()

    class Meta:
        model = FormSubmission
        fields = [
            'id', 'submission_no', 'form_type', 'form_type_name', 'form_type_code',
            'is_vehicle_form', 'requires_witnesses',
            'requester', 'requester_username', 'requester_name', 'requester_position',
            'requester_department', 'values', 'status', 'status_display',
            'is_out_of_jurisdiction', 'vehicle', 'assigned_vehicle_plate',
            'vehicle_type', 'driver', 'assigned_driver_name',
            'witness_1', 'witness_1_name', 'witness_1_approved',
            'witness_2', 'witness_2_name', 'witness_2_approved',
            'departure_time', 'return_time', 'destination_summary',
            'purpose_summary', 'passenger_count', 'approvals', 'trip',
            'created_at', 'updated_at'
        ]

    def get_witness_1_approved(self, obj):
        return obj.approvals.filter(step='WITNESS_1', status='APPROVED').exists()

    def get_witness_2_approved(self, obj):
        return obj.approvals.filter(step='WITNESS_2', status='APPROVED').exists()
