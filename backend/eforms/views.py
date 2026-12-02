import io
import json
from datetime import datetime, date
from django.db import transaction
from django.db.models import Q, F
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from formstudio.authentication import FormStudioJWTAuthentication, check_is_form_admin
from court_shared_py import render_studio_pdf

from .models import (
    FormCategory, FormType, FieldSuggestion,
    VehicleType, Vehicle, Driver,
    FormSubmission, FormApproval, VehicleTrip, FuelLog
)
from .serializers import (
    FormCategorySerializer, FormTypeListSerializer, FormTypeDetailSerializer,
    FieldSuggestionSerializer, VehicleTypeSerializer, VehicleSerializer,
    DriverSerializer, FormSubmissionListSerializer, FormSubmissionDetailSerializer,
    VehicleTripSerializer, FuelLogSerializer
)


def record_field_suggestions(form_code: str, values_dict: dict):
    """
    บันทึกข้อความที่ผู้ใช้กรอกลงใน FieldSuggestion เพื่อใช้เป็น Autocomplete ในครั้งต่อไป
    """
    if not isinstance(values_dict, dict):
        return
    for k, v in values_dict.items():
        if isinstance(v, str):
            clean_v = v.strip()
            # เก็บเฉพาะข้อความที่มีความยาวเหมาะสม ไม่ใช่รหัสผ่าน และไม่ใช่สตริงยาวมาก
            if 2 <= len(clean_v) <= 250 and not any(secret_word in k.lower() for secret_word in ('pass', 'token', 'secret', 'key')):
                try:
                    obj, created = FieldSuggestion.objects.get_or_create(
                        form_code=form_code or '',
                        field_name=k,
                        value=clean_v,
                        defaults={'usage_count': 1}
                    )
                    if not created:
                        FieldSuggestion.objects.filter(pk=obj.pk).update(
                            usage_count=F('usage_count') + 1,
                            last_used_at=timezone.now()
                        )
                except Exception:
                    pass


class FormCategoryViewSet(viewsets.ModelViewSet):
    authentication_classes = [FormStudioJWTAuthentication]
    permission_classes = [AllowAny]
    queryset = FormCategory.objects.all()
    serializer_class = FormCategorySerializer

    def get_queryset(self):
        qs = FormCategory.objects.all()
        active_only = self.request.query_params.get('active_only', 'false').lower() == 'true'
        if active_only:
            qs = qs.filter(is_active=True)
        return qs.order_by('sort_order', 'id')


class FormTypeViewSet(viewsets.ModelViewSet):
    authentication_classes = [FormStudioJWTAuthentication]
    permission_classes = [AllowAny]
    queryset = FormType.objects.all()

    def get_serializer_class(self):
        if self.action in ('retrieve', 'create', 'update', 'partial_update'):
            return FormTypeDetailSerializer
        return FormTypeListSerializer

    def get_queryset(self):
        qs = FormType.objects.select_related('category').all()
        cat = self.request.query_params.get('category')
        if cat:
            qs = qs.filter(category__code=cat)
        is_vehicle = self.request.query_params.get('is_vehicle_form')
        if is_vehicle is not None:
            qs = qs.filter(is_vehicle_form=(is_vehicle.lower() == 'true'))
        active_only = self.request.query_params.get('active_only', 'false').lower() == 'true'
        if active_only:
            qs = qs.filter(is_active=True)
        return qs.order_by('sort_order', 'id')

    @action(detail=True, methods=['post'], url_path='duplicate')
    def duplicate(self, request, pk=None):
        form_type = self.get_object()
        new_code = f"{form_type.code}_COPY_{timezone.now().strftime('%H%M%S')}"
        new_obj = FormType.objects.create(
            code=new_code,
            name=f"{form_type.name} (สำเนา)",
            category=form_type.category,
            description=form_type.description,
            paper_preset=form_type.paper_preset,
            width_mm=form_type.width_mm,
            height_mm=form_type.height_mm,
            orientation=form_type.orientation,
            fields_schema=form_type.fields_schema,
            layout_json=form_type.layout_json,
            requires_approval=form_type.requires_approval,
            is_vehicle_form=form_type.is_vehicle_form,
            sort_order=form_type.sort_order + 1,
            is_active=True,
            created_by=request.user if request.user.is_authenticated else None,
        )
        serializer = FormTypeDetailSerializer(new_obj)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class FieldSuggestionViewSet(viewsets.ViewSet):
    authentication_classes = [FormStudioJWTAuthentication]
    permission_classes = [AllowAny]

    def list(self, request):
        field_name = request.query_params.get('field_name', '').strip()
        form_code = request.query_params.get('form_code', '').strip()
        q = request.query_params.get('q', '').strip()

        qs = FieldSuggestion.objects.all()
        if field_name:
            qs = qs.filter(field_name=field_name)
        if form_code:
            qs = qs.filter(Q(form_code=form_code) | Q(form_code=''))
        if q:
            qs = qs.filter(value__icontains=q)

        suggestions = list(qs.order_by('-usage_count', '-last_used_at')[:25].values('field_name', 'value', 'usage_count'))
        return Response({'results': suggestions})

    def create(self, request):
        field_name = request.data.get('field_name', '').strip()
        form_code = request.data.get('form_code', '').strip()
        value = request.data.get('value', '').strip()
        if not field_name or not value:
            return Response({'error': 'field_name and value are required'}, status=status.HTTP_400_BAD_REQUEST)

        obj, created = FieldSuggestion.objects.get_or_create(
            form_code=form_code,
            field_name=field_name,
            value=value,
            defaults={'usage_count': 1}
        )
        if not created:
            FieldSuggestion.objects.filter(pk=obj.pk).update(
                usage_count=F('usage_count') + 1,
                last_used_at=timezone.now()
            )
        return Response({'success': True, 'field_name': field_name, 'value': value})


class VehicleTypeViewSet(viewsets.ModelViewSet):
    authentication_classes = [FormStudioJWTAuthentication]
    permission_classes = [AllowAny]
    queryset = VehicleType.objects.filter(is_active=True).order_by('sort_order', 'id')
    serializer_class = VehicleTypeSerializer


class VehicleViewSet(viewsets.ModelViewSet):
    authentication_classes = [FormStudioJWTAuthentication]
    permission_classes = [AllowAny]
    queryset = Vehicle.objects.select_related('vehicle_type').all()
    serializer_class = VehicleSerializer

    def get_queryset(self):
        qs = Vehicle.objects.select_related('vehicle_type').all()
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        type_code = self.request.query_params.get('type')
        if type_code:
            qs = qs.filter(vehicle_type__code=type_code)
        active_only = self.request.query_params.get('active_only', 'false').lower() == 'true'
        if active_only:
            qs = qs.filter(is_active=True)
        return qs.order_by('vehicle_type__sort_order', 'license_plate')


class DriverViewSet(viewsets.ModelViewSet):
    authentication_classes = [FormStudioJWTAuthentication]
    permission_classes = [AllowAny]
    queryset = Driver.objects.all().order_by('full_name')
    serializer_class = DriverSerializer

    def get_queryset(self):
        qs = Driver.objects.all()
        active_only = self.request.query_params.get('active_only', 'false').lower() == 'true'
        if active_only:
            qs = qs.filter(is_active=True)
        return qs.order_by('full_name')


class FormSubmissionViewSet(viewsets.ModelViewSet):
    authentication_classes = [FormStudioJWTAuthentication]
    permission_classes = [AllowAny]
    queryset = FormSubmission.objects.all()

    def get_serializer_class(self):
        if self.action in ('retrieve', 'create', 'update', 'partial_update'):
            return FormSubmissionDetailSerializer
        return FormSubmissionListSerializer

    def get_queryset(self):
        qs = FormSubmission.objects.select_related('form_type', 'vehicle', 'driver', 'requester').prefetch_related('approvals').all()
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        form_code = self.request.query_params.get('form_code')
        if form_code:
            qs = qs.filter(form_type__code=form_code)
        search = self.request.query_params.get('q')
        if search:
            qs = qs.filter(
                Q(submission_no__icontains=search) |
                Q(requester_name__icontains=search) |
                Q(destination_summary__icontains=search) |
                Q(purpose_summary__icontains=search)
            )
        my_only = self.request.query_params.get('my_only', 'false').lower() == 'true'
        if my_only and self.request.user and self.request.user.is_authenticated:
            qs = qs.filter(Q(requester=self.request.user) | Q(requester_username=self.request.user.username))

        return qs.order_by('-created_at')

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        form_type_id = data.get('form_type')
        form_type = FormType.objects.get(pk=form_type_id)

        # Generate unique submission number: EF-YYYY-XXXX
        now = timezone.now()
        year_str = str(now.year + 543)  # พ.ศ.
        count_this_year = FormSubmission.objects.filter(submission_no__startswith=f"EF-{year_str}-").count()
        submission_no = f"EF-{year_str}-{count_this_year + 1:04d}"

        user = request.user if request.user.is_authenticated else None
        requester_username = user.username if user else (data.get('requester_username') or '')
        requester_name = (
            getattr(user, 'display_name', '') or getattr(user, 'get_full_name', lambda: '')() or user.username
        ) if user else (data.get('requester_name') or 'ผู้ขอใช้บริการ')
        requester_position = getattr(user, 'position', '') if user else (data.get('requester_position') or '')
        requester_department = getattr(user, 'department', '') if user else (data.get('requester_department') or '')

        values = data.get('values', {})
        if isinstance(values, str):
            try:
                values = json.loads(values)
            except Exception:
                values = {}

        # Allow explicit override from form inputs
        if values.get('requester_name'):
            requester_name = values['requester_name']
        if values.get('requester_position'):
            requester_position = values['requester_position']

        # Determine out of jurisdiction flag
        is_out = bool(values.get('is_out_of_jurisdiction', False) or data.get('is_out_of_jurisdiction', False))

        # Vehicle specific fields
        dest_1 = values.get('destination_1', '')
        dest_2 = values.get('destination_2', '')
        dest_3 = values.get('destination_3', '')
        dest_list = [d for d in [dest_1, dest_2, dest_3] if d]
        dest_summary = ', '.join(dest_list)

        purp_1 = values.get('purpose_1', '')
        purp_2 = values.get('purpose_2', '')
        purp_3 = values.get('purpose_3', '')
        purp_list = [p for p in [purp_1, purp_2, purp_3] if p]
        purp_summary = ', '.join(purp_list)

        try:
            p_count = int(values.get('passenger_count', 1))
        except (ValueError, TypeError):
            p_count = 1

        # Automatically learn suggestions from input
        record_field_suggestions(form_type.code, values)

        submit_now = data.get('submit_now', True)
        initial_status = 'PENDING_DIRECTOR' if (submit_now and form_type.requires_approval) else ('APPROVED' if not form_type.requires_approval else 'DRAFT')

        submission = FormSubmission.objects.create(
            submission_no=submission_no,
            form_type=form_type,
            requester=user,
            requester_username=requester_username,
            requester_name=requester_name,
            requester_position=requester_position,
            requester_department=requester_department,
            values=values,
            status=initial_status,
            is_out_of_jurisdiction=is_out,
            destination_summary=dest_summary,
            purpose_summary=purp_summary,
            passenger_count=p_count,
        )

        serializer = FormSubmissionDetailSerializer(submission)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='action')
    def perform_action(self, request, pk=None):
        """
        จัดการ Workflow การอนุมัติ:
        - submit: ยื่นเสนอ ผอ.
        - director_approve: ผอ. อนุมัติ (ถ้าในเขต จบอนุมัติ / ถ้านอกเขต ส่งต่อหัวหน้าศาล)
        - chief_approve: หัวหน้าศาลอนุมัติ
        - reject: ไม่อนุมัติ
        """
        submission = self.get_object()
        action_name = request.data.get('action')
        comment = request.data.get('comment', '').strip()
        assigned_vehicle_id = request.data.get('assigned_vehicle')
        assigned_driver_id = request.data.get('assigned_driver')

        user = request.user if request.user.is_authenticated else None
        approver_name = getattr(user, 'display_name', '') or getattr(user, 'username', 'เจ้าหน้าที่')
        approver_position = getattr(user, 'position', '') or 'ผู้อนุมัติ'

        now = timezone.now()

        with transaction.atomic():
            if action_name == 'submit':
                submission.status = 'PENDING_DIRECTOR'
                submission.save(update_fields=['status', 'updated_at'])

            elif action_name == 'director_approve':
                # ผอ. สั่งการจัดรถและพนักงานขับรถ
                if assigned_vehicle_id:
                    submission.vehicle_id = assigned_vehicle_id
                if assigned_driver_id:
                    submission.driver_id = assigned_driver_id

                # บันทึกประวัติการอนุมัติของ ผอ.
                FormApproval.objects.create(
                    submission=submission,
                    step='DIRECTOR',
                    approver=user,
                    approver_username=user.username if user else '',
                    approver_name=request.data.get('approver_name') or approver_name,
                    approver_position=request.data.get('approver_position') or approver_position or 'ผู้อำนวยการฯ',
                    approver_role='DIRECTOR',
                    status='APPROVED',
                    comment=comment or 'เห็นควรจัดรถตามเสนอ',
                    assigned_vehicle_id=submission.vehicle_id,
                    assigned_driver_id=submission.driver_id,
                    action_at=now,
                )

                if submission.is_out_of_jurisdiction:
                    # นอกเขตอำนาจศาล -> เสนอต่อผู้พิพากษาหัวหน้าศาล
                    submission.status = 'PENDING_CHIEF'
                else:
                    # ในเขตอำนาจศาล -> จบการอนุมัติที่ ผอ.
                    submission.status = 'APPROVED'
                    # สร้าง VehicleTrip เตรียมไว้บันทึกไมล์
                    if submission.vehicle:
                        VehicleTrip.objects.get_or_create(
                            submission=submission,
                            defaults={
                                'vehicle': submission.vehicle,
                                'driver': submission.driver,
                                'start_mileage': submission.vehicle.current_mileage,
                                'route_summary': submission.destination_summary,
                            }
                        )
                submission.save()

            elif action_name == 'chief_approve':
                # หัวหน้าศาลอนุมัติ
                FormApproval.objects.create(
                    submission=submission,
                    step='CHIEF_JUDGE',
                    approver=user,
                    approver_username=user.username if user else '',
                    approver_name=request.data.get('approver_name') or approver_name,
                    approver_position=request.data.get('approver_position') or approver_position or 'ผู้พิพากษาหัวหน้าศาล',
                    approver_role='CHIEF_JUDGE',
                    status='APPROVED',
                    comment=comment or 'อนุญาต',
                    assigned_vehicle_id=submission.vehicle_id,
                    assigned_driver_id=submission.driver_id,
                    action_at=now,
                )
                submission.status = 'APPROVED'
                if submission.vehicle:
                    VehicleTrip.objects.get_or_create(
                        submission=submission,
                        defaults={
                            'vehicle': submission.vehicle,
                            'driver': submission.driver,
                            'start_mileage': submission.vehicle.current_mileage,
                            'route_summary': submission.destination_summary,
                        }
                    )
                submission.save()

            elif action_name == 'reject':
                step = 'CHIEF_JUDGE' if submission.status == 'PENDING_CHIEF' else 'DIRECTOR'
                FormApproval.objects.create(
                    submission=submission,
                    step=step,
                    approver=user,
                    approver_username=user.username if user else '',
                    approver_name=request.data.get('approver_name') or approver_name,
                    approver_position=request.data.get('approver_position') or approver_position,
                    approver_role=step,
                    status='REJECTED',
                    comment=comment or 'ไม่อนุมัติ',
                    action_at=now,
                )
                submission.status = 'REJECTED'
                submission.save()

            else:
                return Response({'error': f"Unknown action: {action_name}"}, status=status.HTTP_400_BAD_REQUEST)

        serializer = FormSubmissionDetailSerializer(submission)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='complete-trip')
    def complete_trip(self, request, pk=None):
        """
        บันทึกเลขไมล์ขากลับ ค่าน้ำมันเชื้อเพลิง และปิดภารกิจ
        """
        submission = self.get_object()
        trip, _ = VehicleTrip.objects.get_or_create(
            submission=submission,
            defaults={
                'vehicle': submission.vehicle,
                'driver': submission.driver,
                'start_mileage': submission.vehicle.current_mileage if submission.vehicle else 0.0,
            }
        )

        try:
            end_mileage = float(request.data.get('end_mileage', 0.0))
        except (ValueError, TypeError):
            end_mileage = trip.start_mileage

        start_mileage = float(request.data.get('start_mileage') or trip.start_mileage)
        total_dist = max(0.0, end_mileage - start_mileage)

        trip.start_mileage = start_mileage
        trip.end_mileage = end_mileage
        trip.total_distance = total_dist
        trip.certified_by_driver = bool(request.data.get('certified_by_driver', True))
        trip.certified_by_requester = bool(request.data.get('certified_by_requester', True))
        trip.notes = request.data.get('notes', '')
        trip.is_completed = True
        trip.save()

        # Update vehicle mileage
        if trip.vehicle and end_mileage > trip.vehicle.current_mileage:
            trip.vehicle.current_mileage = end_mileage
            trip.vehicle.save(update_fields=['current_mileage', 'updated_at'])

        # Record FuelLog if liters provided
        fuel_liters = float(request.data.get('fuel_liters', 0.0) or 0.0)
        fuel_amount = float(request.data.get('fuel_amount', 0.0) or 0.0)
        if fuel_liters > 0:
            FuelLog.objects.create(
                trip=trip,
                vehicle=trip.vehicle,
                fill_date=request.data.get('fill_date') or timezone.now().date(),
                station_name=request.data.get('station_name', ''),
                fuel_type=trip.vehicle.fuel_type if trip.vehicle else 'ดีเซล',
                liters=fuel_liters,
                amount_baht=fuel_amount,
                receipt_number=request.data.get('receipt_number', ''),
                mileage_at_fill=end_mileage,
                recorded_by=request.user if request.user.is_authenticated else None,
            )

        # Update values dictionary with trip numbers so reprinting shows them
        v = submission.values or {}
        v['start_mileage'] = f"{start_mileage:,.0f}"
        v['end_mileage'] = f"{end_mileage:,.0f}"
        v['total_distance'] = f"{total_dist:,.0f}"
        if fuel_liters > 0:
            v['fuel_used_liters'] = f"{fuel_liters:.1f}"
        submission.values = v
        submission.status = 'COMPLETED'
        submission.save(update_fields=['values', 'status', 'updated_at'])

        serializer = FormSubmissionDetailSerializer(submission)
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='render-pdf')
    def render_pdf(self, request, pk=None):
        """
        เรนเดอร์เอกสารสำหรับพิมพ์ด้วย Court Document Studio Engine 1:1 เป็น PDF
        """
        submission = self.get_object()
        form_type = submission.form_type
        layout_dict = dict(form_type.layout_json or {})
        if not layout_dict.get('elements_schema') and layout_dict.get('elements'):
            layout_dict['elements_schema'] = layout_dict['elements']
        layout_dict.setdefault('width_mm', form_type.width_mm or 210.0)
        layout_dict.setdefault('height_mm', form_type.height_mm or 297.0)
        layout_dict.setdefault('orientation', form_type.orientation or 'portrait')
        layout_dict.setdefault('name', form_type.name)

        # Build values mapping
        data_dict = dict(submission.values or {})

        # Standard system mappings
        created_local = timezone.localtime(submission.created_at)
        data_dict['submission_no'] = submission.submission_no
        data_dict['requester_name'] = (data_dict.get('requester_name') or '').strip() or submission.requester_name
        data_dict['requester_position'] = (data_dict.get('requester_position') or '').strip() or submission.requester_position
        data_dict['requester_department'] = (data_dict.get('requester_department') or '').strip() or submission.requester_department
        data_dict['request_date'] = (data_dict.get('request_date') or '').strip() or f"{created_local.day:02d}/{created_local.month:02d}/{created_local.year + 543}"
        data_dict['return_date'] = (data_dict.get('return_date') or '').strip() or data_dict['request_date']

        # เรียน ผอ. (ในเขต) หรือ ผู้พิพากษาหัวหน้าศาล (นอกเขต)
        if submission.is_out_of_jurisdiction:
            data_dict['approval_to_person'] = 'ผู้พิพากษาหัวหน้าศาลแขวงเชียงดาว'
        else:
            data_dict['approval_to_person'] = 'ผู้อำนวยการสำนักงานประจำศาลแขวงเชียงดาว'

        # Vehicle specific checkbox markers
        v_type_name = str(data_dict.get('vehicle_type_name') or '')
        if not v_type_name and submission.vehicle_type:
            v_type_name = submission.vehicle_type.name

        data_dict['cb_van'] = '[ / ]' if 'ตู้' in v_type_name else '[   ]'
        data_dict['cb_pickup'] = '[ / ]' if 'กระบะ' in v_type_name else '[   ]'
        data_dict['cb_sedan'] = '[ / ]' if 'เก๋ง' in v_type_name else '[   ]'
        data_dict['cb_truck'] = '[ / ]' if 'บรรทุก' in v_type_name or '๖ ล้อ' in v_type_name else '[   ]'
        data_dict['cb_moto'] = '[ / ]' if 'จักรยานยนต์' in v_type_name or 'มอเตอร์ไซค์' in v_type_name else '[   ]'

        # Vehicle assignment
        if submission.vehicle:
            data_dict['assigned_plate'] = submission.vehicle.license_plate
        elif not (data_dict.get('assigned_plate') or '').strip():
            data_dict['assigned_plate'] = '........................................'

        # Driver assignment
        if submission.driver:
            data_dict['assigned_driver'] = submission.driver.full_name
        elif not (data_dict.get('assigned_driver') or '').strip():
            data_dict['assigned_driver'] = '........................................'

        # Approvals information
        dir_approval = submission.approvals.filter(step='DIRECTOR').order_by('-id').first()
        chief_approval = submission.approvals.filter(step='CHIEF_JUDGE').order_by('-id').first()

        if dir_approval:
            data_dict['director_name'] = dir_approval.approver_name
            data_dict['director_position'] = dir_approval.approver_position
        if not (data_dict.get('director_name') or '').strip():
            data_dict['director_name'] = 'นางสาวณิชชารีย์ ทรงวุฒิ'
            data_dict['director_position'] = 'ผู้อำนวยการสำนักงานประจำศาลแขวงเชียงดาว'

        if chief_approval:
            data_dict['chief_judge_name'] = chief_approval.approver_name
            data_dict['chief_judge_position'] = chief_approval.approver_position
        if not (data_dict.get('chief_judge_name') or '').strip():
            data_dict['chief_judge_name'] = 'นายกิตติคุณ ศิริรุ่งโรจน์'
            data_dict['chief_judge_position'] = 'ผู้พิพากษาหัวหน้าศาลแขวงเชียงดาว'

        # Final approver depends on jurisdiction
        if submission.is_out_of_jurisdiction:
            data_dict['approver_final_name'] = data_dict['chief_judge_name']
            data_dict['approver_final_position'] = data_dict['chief_judge_position']
        else:
            data_dict['approver_final_name'] = data_dict['director_name']
            data_dict['approver_final_position'] = data_dict['director_position']

        is_approved = submission.status in ('APPROVED', 'COMPLETED')
        is_rejected = submission.status == 'REJECTED'
        data_dict['cb_approved'] = '[ / ]' if is_approved else '[   ]'
        data_dict['cb_rejected'] = '[ / ]' if is_rejected else '[   ]'
        last_approval = chief_approval or dir_approval
        data_dict['approval_comment'] = (last_approval.comment if (last_approval and is_rejected) else '') or ''
        data_dict['approval_decision'] = 'อนุญาต' if is_approved else (
            'ไม่อนุมัติ' if is_rejected else 'อยู่ระหว่างพิจารณา'
        )

        # Trip / Mileage
        trip = getattr(submission, 'trip', None)
        if trip:
            data_dict['start_mileage'] = f"{trip.start_mileage:,.0f}"
            data_dict['end_mileage'] = f"{trip.end_mileage:,.0f}" if trip.end_mileage is not None else '.........'
            data_dict['total_distance'] = f"{trip.total_distance:,.0f}" if trip.total_distance > 0 else '.........'
            if not (str(data_dict.get('fuel_used_liters') or '')).strip():
                total_fuel = sum(fl.liters for fl in trip.fuel_logs.all())
                data_dict['fuel_used_liters'] = f"{total_fuel:.1f}" if total_fuel > 0 else '-'
        else:
            data_dict.setdefault('start_mileage', '.........')
            data_dict.setdefault('end_mileage', '.........')
            data_dict.setdefault('total_distance', '.........')
            data_dict.setdefault('fuel_used_liters', '.........')

        now_local = timezone.localtime()
        now_thai_str = f"{now_local.day:02d}/{now_local.month:02d}/{now_local.year + 543} {now_local:%H:%M} น."
        pdf_bytes = render_studio_pdf(
            template_dict=layout_dict,
            values=data_dict,
            print_audit_text=f"พิมพ์จากระบบ eForms ศาลแขวงเชียงดาว เลขที่ {submission.submission_no} เมื่อวันที่ {now_thai_str}"
        )

        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        filename = f"{submission.submission_no}.pdf"
        response['Content-Disposition'] = f'inline; filename="{filename}"'
        return response


class RenderStudioPreviewView(APIView):
    """
    เรนเดอร์ PDF สดจากข้อมูลและ Layout JSON ที่ส่งมาจากหน้าแก้ไข CourtDocumentStudioDialog
    """
    authentication_classes = [FormStudioJWTAuthentication]
    permission_classes = [AllowAny]

    def post(self, request):
        layout_dict = request.data.get('layout_json') or {}
        values = request.data.get('values') or {}

        now_local = timezone.localtime()
        now_thai_str = f"{now_local.day:02d}/{now_local.month:02d}/{now_local.year + 543} {now_local:%H:%M} น."
        pdf_bytes = render_studio_pdf(
            template_dict=layout_dict,
            values=values,
            print_audit_text=f"ตัวอย่างเอกสาร Court Document Studio - {now_thai_str}"
        )
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = 'inline; filename="preview.pdf"'
        return response
