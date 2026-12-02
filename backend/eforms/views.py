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

from django.contrib.auth import get_user_model
from formstudio.authentication import FormStudioJWTAuthentication, check_is_form_admin
from portal.models import PortalApp, UserAppPermission
from portal.court_notify import send_portal_notification, resolve_portal_notification
from court_shared_py import render_studio_pdf

User = get_user_model()


def _get_eform_portal_app_code() -> str:
    try:
        app = PortalApp.objects.filter(code__in=['court_form', 'court_form_local'], is_active=True).order_by('id').first()
        if app:
            return app.code
    except Exception:
        pass
    return 'court_form_local'


def _format_user_full_name(u) -> str:
    if not u:
        return ''
    disp = getattr(u, 'display_name', '') or ''
    if disp.strip():
        return disp.strip()
    title = getattr(u, 'title', '') or ''
    first = getattr(u, 'first_name', '') or ''
    last = getattr(u, 'last_name', '') or ''
    full = f"{title}{first} {last}".strip()
    return full or u.username


def _get_director_user_ids() -> list[int]:
    ids = set()
    try:
        # 1. จากตำแหน่งที่มีคำว่า "ผู้อำนวยการ"
        for uid in User.objects.filter(is_active=True, position__icontains='ผู้อำนวยการ').values_list('id', flat=True):
            ids.add(int(uid))
        # 2. จากสิทธิ์ใน GDMS / Portal (app_role='director')
        for uid in UserAppPermission.objects.filter(can_access=True, app_role__icontains='director').values_list('user_id', flat=True):
            ids.add(int(uid))
    except Exception:
        pass
    return list(ids)


def _get_chief_judge_user_ids() -> list[int]:
    ids = set()
    try:
        for uid in User.objects.filter(is_active=True, position__icontains='หัวหน้าศาล').values_list('id', flat=True):
            ids.add(int(uid))
        for uid in UserAppPermission.objects.filter(can_access=True, app_role__icontains='boss').values_list('user_id', flat=True):
            ids.add(int(uid))
    except Exception:
        pass
    return list(ids)


def _send_eform_mailbox_notification(
    *,
    submission: 'FormSubmission',
    user_ids: list[int],
    subject: str,
    body_text: str,
    action_label: str,
    ref_key: str,
    dedupe_key: str,
    priority: str = 'HIGH',
    action_style: str = 'primary',
    action_icon: str = 'assignment_turned_in',
):
    clean_ids = [int(uid) for uid in (user_ids or []) if uid]
    if not clean_ids:
        return
    app_code = _get_eform_portal_app_code()
    send_portal_notification(
        app_code=app_code,
        app_name='ระบบแบบฟอร์มราชการ (Court eForms)',
        subject=subject,
        body_text=body_text,
        user_ids=clean_ids,
        priority=priority,
        category=f'eforms.{submission.form_type.code.lower()}',
        ref_key=ref_key,
        dedupe_key=dedupe_key,
        actions=[
            {
                'label': action_label,
                'icon': action_icon,
                'style': action_style,
                'app_code': app_code,
                'next_path': f'/?tab=approvals&submission_id={submission.id}',
                'action_params': {
                    'submission_id': submission.id,
                    'submission_no': submission.submission_no,
                },
            }
        ],
    )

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
        if values.get('requester_department'):
            requester_department = values['requester_department']

        # Determine out of jurisdiction flag
        is_out = bool(values.get('is_out_of_jurisdiction', False) or data.get('is_out_of_jurisdiction', False))

        # Witness 1 & Witness 2 (for Attendance Memo / forms requiring witnesses)
        w1_id = data.get('witness_1') or values.get('witness_1_id')
        w2_id = data.get('witness_2') or values.get('witness_2_id')
        w1_user = User.objects.filter(pk=int(w1_id)).first() if w1_id and str(w1_id).isdigit() else None
        w2_user = User.objects.filter(pk=int(w2_id)).first() if w2_id and str(w2_id).isdigit() else None
        w1_name = _format_user_full_name(w1_user) or str(values.get('witness_1_name') or '')
        w2_name = _format_user_full_name(w2_user) or str(values.get('witness_2_name') or '')
        if w1_name:
            values['witness_1_name'] = w1_name
        if w2_name:
            values['witness_2_name'] = w2_name

        # Vehicle or Attendance summary fields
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

        if form_type.code == 'ATTENDANCE_MEMO' or values.get('reason_type'):
            r_type = str(values.get('reason_type') or '').strip()
            inc_date = str(values.get('incident_date') or '').strip()
            half_p = str(values.get('half_day_period') or '').strip()
            r_other = str(values.get('reason_other') or '').strip()
            parts = [r_type]
            if half_p and half_p != '-' and 'ครึ่งวัน' in r_type:
                parts.append(f"({half_p})")
            if inc_date:
                parts.append(f"เมื่อวันที่ {inc_date}")
            if r_other:
                parts.append(f"- {r_other}")
            purp_summary = ' '.join(p for p in parts if p)
            dest_summary = f"พยาน: {w1_name or '-'}, {w2_name or '-'}"

        try:
            p_count = int(values.get('passenger_count', 1))
        except (ValueError, TypeError):
            p_count = 1

        # Automatically learn suggestions from input
        record_field_suggestions(form_type.code, values)

        submit_now = data.get('submit_now', True)
        if not submit_now:
            initial_status = 'DRAFT'
        elif form_type.requires_witnesses:
            initial_status = 'PENDING_WITNESSES'
        elif form_type.requires_approval:
            initial_status = 'PENDING_DIRECTOR'
        else:
            initial_status = 'APPROVED'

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
            witness_1=w1_user,
            witness_1_name=w1_name,
            witness_2=w2_user,
            witness_2_name=w2_name,
        )

        # ส่งข้อความแจ้งเตือนเข้า Court Mailbox พร้อม Hot Link
        if initial_status == 'PENDING_WITNESSES':
            for slot_no, w_user in ((1, w1_user), (2, w2_user)):
                if w_user:
                    _send_eform_mailbox_notification(
                        submission=submission,
                        user_ids=[w_user.id],
                        subject=f"[ขอเชิญรับทราบเป็นพยาน] {form_type.name} - {requester_name}",
                        body_text=(
                            f"เรียน {_format_user_full_name(w_user)}\n"
                            f"{requester_name} ({requester_position}) ได้ยื่น{form_type.name}\n"
                            f"เลขที่คำขอ: {submission_no}\n"
                            f"รายละเอียด: {purp_summary or '-'}\n"
                            f"และระบุชื่อท่านเป็นพยานคนที่ {slot_no}\n\n"
                            f"กรุณาคลิกปุ่มด้านล่างเพื่อเปิดหน้ายืนยันรับทราบเป็นพยานในระบบได้ทันที"
                        ),
                        action_label=f'เปิดหน้ายืนยันรับทราบเป็นพยานคนที่ {slot_no}',
                        ref_key=f'eform_witness:{submission.id}:{slot_no}',
                        dedupe_key=f'eform-witness-{submission.id}-{slot_no}',
                        action_icon='how_to_reg',
                    )
        elif initial_status == 'PENDING_DIRECTOR':
            dir_ids = _get_director_user_ids()
            if dir_ids:
                _send_eform_mailbox_notification(
                    submission=submission,
                    user_ids=dir_ids,
                    subject=f"[รอ ผอ. พิจารณา] {form_type.name} - {requester_name}",
                    body_text=(
                        f"มีคำขอรอการพิจารณาจากผู้อำนวยการฯ\n"
                        f"เลขที่คำขอ: {submission_no}\n"
                        f"ผู้ขอ: {requester_name} ({requester_position})\n"
                        f"รายละเอียด: {purp_summary or dest_summary or '-'}\n\n"
                        f"คลิกปุ่มด้านล่างเพื่อเปิดหน้าพิจารณาสั่งการได้ทันที"
                    ),
                    action_label='เปิดหน้าพิจารณาอนุมัติ (ผอ.)',
                    ref_key=f'eform_director:{submission.id}',
                    dedupe_key=f'eform-director-{submission.id}',
                    action_icon='assignment_turned_in',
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
                submission.status = 'PENDING_WITNESSES' if submission.form_type.requires_witnesses else 'PENDING_DIRECTOR'
                submission.save(update_fields=['status', 'updated_at'])

            elif action_name == 'witness_acknowledge':
                # พยานคนที่ 1 หรือ พยานคนที่ 2 กดรับทราบในระบบ
                requested_slot = request.data.get('witness_slot')
                slot = None
                if requested_slot in (1, '1', 'WITNESS_1'):
                    slot = 1
                elif requested_slot in (2, '2', 'WITNESS_2'):
                    slot = 2
                elif user:
                    if submission.witness_1_id == user.id and not submission.approvals.filter(step='WITNESS_1', status='APPROVED').exists():
                        slot = 1
                    elif submission.witness_2_id == user.id and not submission.approvals.filter(step='WITNESS_2', status='APPROVED').exists():
                        slot = 2

                if slot not in (1, 2):
                    # Admin fallback: pick first unapproved witness slot
                    if not submission.approvals.filter(step='WITNESS_1', status='APPROVED').exists():
                        slot = 1
                    elif not submission.approvals.filter(step='WITNESS_2', status='APPROVED').exists():
                        slot = 2
                    else:
                        return Response({'error': 'พยานทั้ง 2 คนได้รับทราบครบถ้วนแล้ว'}, status=status.HTTP_400_BAD_REQUEST)

                step_code = f'WITNESS_{slot}'
                w_name = (
                    (submission.witness_1_name if slot == 1 else submission.witness_2_name)
                    or request.data.get('approver_name')
                    or approver_name
                )
                FormApproval.objects.update_or_create(
                    submission=submission,
                    step=step_code,
                    defaults={
                        'approver': user,
                        'approver_username': user.username if user else '',
                        'approver_name': w_name,
                        'approver_position': request.data.get('approver_position') or approver_position or f'พยานคนที่ {slot}',
                        'approver_role': step_code,
                        'status': 'APPROVED',
                        'comment': comment or 'รับทราบและยืนยันข้อเท็จจริงในฐานะพยาน',
                        'action_at': now,
                    }
                )
                app_code = _get_eform_portal_app_code()
                resolve_portal_notification(
                    app_code=app_code,
                    ref_key=f'eform_witness:{submission.id}:{slot}',
                    resolved_by_text=f'พยานคนที่ {slot} ({w_name}) รับทราบแล้ว',
                )

                # ตรวจสอบว่าพยานรับทราบครบทั้ง 2 คนแล้วหรือยัง
                w1_ok = submission.approvals.filter(step='WITNESS_1', status='APPROVED').exists()
                w2_ok = submission.approvals.filter(step='WITNESS_2', status='APPROVED').exists()
                if w1_ok and w2_ok:
                    submission.status = 'PENDING_DIRECTOR'
                    submission.save(update_fields=['status', 'updated_at'])
                    dir_ids = _get_director_user_ids()
                    if dir_ids:
                        _send_eform_mailbox_notification(
                            submission=submission,
                            user_ids=dir_ids,
                            subject=f"[พยานรับทราบครบ 2 คนแล้ว - รอ ผอ. พิจารณา] {submission.form_type.name} - {submission.requester_name}",
                            body_text=(
                                f"บันทึกข้อความผ่านการรับทราบจากพยานครบทั้ง 2 คนแล้ว และส่งเสนอต่อผู้อำนวยการฯ\n"
                                f"เลขที่คำขอ: {submission.submission_no}\n"
                                f"ผู้เสนอ: {submission.requester_name} ({submission.requester_position})\n"
                                f"รายละเอียด: {submission.purpose_summary or '-'}\n"
                                f"พยาน 1: {submission.witness_1_name or '-'} (รับทราบแล้ว)\n"
                                f"พยาน 2: {submission.witness_2_name or '-'} (รับทราบแล้ว)\n\n"
                                f"คลิกปุ่มด้านล่างเพื่อเปิดหน้าพิจารณาสั่งการและพิมพ์เอกสารได้ทันที"
                            ),
                            action_label='เปิดหน้าพิจารณาอนุมัติ (ผู้อำนวยการฯ)',
                            ref_key=f'eform_director:{submission.id}',
                            dedupe_key=f'eform-director-{submission.id}',
                            action_icon='assignment_turned_in',
                        )

            elif action_name == 'director_approve':
                # ผอ. สั่งการจัดรถและพนักงานขับรถ (เฉพาะแบบขอใช้รถ) หรือพิจารณาสั่งการบันทึกข้อความ
                if assigned_vehicle_id:
                    submission.vehicle_id = assigned_vehicle_id
                if assigned_driver_id:
                    submission.driver_id = assigned_driver_id

                default_dir_comment = (
                    'เห็นควรจัดรถตามเสนอ'
                    if submission.form_type.is_vehicle_form
                    else 'ทราบ\nให้เพิ่มรายงานและหมายเหตุในระบบฯ'
                )

                # บันทึกประวัติการอนุมัติของ ผอ.
                FormApproval.objects.create(
                    submission=submission,
                    step='DIRECTOR',
                    approver=user,
                    approver_username=user.username if user else '',
                    approver_name=request.data.get('approver_name') or approver_name,
                    approver_position=request.data.get('approver_position') or approver_position or 'ผู้อำนวยการสำนักงานประจำศาลแขวงเชียงดาว',
                    approver_role='DIRECTOR',
                    status='APPROVED',
                    comment=comment or default_dir_comment,
                    assigned_vehicle_id=submission.vehicle_id,
                    assigned_driver_id=submission.driver_id,
                    action_at=now,
                )

                app_code = _get_eform_portal_app_code()
                resolve_portal_notification(
                    app_code=app_code,
                    ref_key=f'eform_director:{submission.id}',
                    resolved_by_text=f'ผู้อำนวยการฯ ({approver_name}) พิจารณาสั่งการแล้ว',
                )

                if submission.is_out_of_jurisdiction:
                    # นอกเขตอำนาจศาล -> เสนอต่อผู้พิพากษาหัวหน้าศาล
                    submission.status = 'PENDING_CHIEF'
                    chief_ids = _get_chief_judge_user_ids()
                    if chief_ids:
                        _send_eform_mailbox_notification(
                            submission=submission,
                            user_ids=chief_ids,
                            subject=f"[รอหัวหน้าศาลอนุมัติ] {submission.form_type.name} - {submission.requester_name}",
                            body_text=(
                                f"ผู้อำนวยการฯ พิจารณาเห็นชอบแล้ว ขอเสนอผู้พิพากษาหัวหน้าศาลสั่งการ\n"
                                f"เลขที่คำขอ: {submission.submission_no}\n"
                                f"ผู้ขอ: {submission.requester_name}\n"
                                f"รายละเอียด: {submission.purpose_summary or submission.destination_summary or '-'}"
                            ),
                            action_label='เปิดหน้าพิจารณาอนุมัติ (หัวหน้าศาล)',
                            ref_key=f'eform_chief:{submission.id}',
                            dedupe_key=f'eform-chief-{submission.id}',
                            action_icon='gavel',
                        )
                else:
                    # ในเขตอำนาจศาล หรือ บันทึกข้อความลงเวลา -> จบการอนุมัติที่ ผอ.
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
                    if submission.requester_id:
                        _send_eform_mailbox_notification(
                            submission=submission,
                            user_ids=[submission.requester_id],
                            subject=f"[อนุมัติเรียบร้อย] {submission.form_type.name} ({submission.submission_no})",
                            body_text=(
                                f"คำขอของท่านได้รับการอนุมัติจากผู้อำนวยการฯ เรียบร้อยแล้ว\n"
                                f"เลขที่คำขอ: {submission.submission_no}\n"
                                f"คำสั่ง: {comment or default_dir_comment}\n\n"
                                f"คลิกปุ่มด้านล่างเพื่อเปิดดูและพิมพ์เอกสาร PDF"
                            ),
                            action_label='เปิดดูและพิมพ์เอกสาร (PDF)',
                            ref_key=f'eform_approved:{submission.id}',
                            dedupe_key=f'eform-approved-{submission.id}',
                            priority='NORMAL',
                            action_style='success',
                            action_icon='print',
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
                app_code = _get_eform_portal_app_code()
                resolve_portal_notification(
                    app_code=app_code,
                    ref_key=f'eform_chief:{submission.id}',
                    resolved_by_text=f'ผู้พิพากษาหัวหน้าศาล ({approver_name}) อนุญาตแล้ว',
                )
                if submission.requester_id:
                    _send_eform_mailbox_notification(
                        submission=submission,
                        user_ids=[submission.requester_id],
                        subject=f"[อนุมัติเรียบร้อย] {submission.form_type.name} ({submission.submission_no})",
                        body_text=(
                            f"คำขอของท่านได้รับอนุญาตจากผู้พิพากษาหัวหน้าศาลเรียบร้อยแล้ว\n"
                            f"เลขที่คำขอ: {submission.submission_no}\n\n"
                            f"คลิกปุ่มด้านล่างเพื่อเปิดดูและพิมพ์เอกสาร PDF"
                        ),
                        action_label='เปิดดูและพิมพ์เอกสาร (PDF)',
                        ref_key=f'eform_approved:{submission.id}',
                        dedupe_key=f'eform-approved-{submission.id}',
                        priority='NORMAL',
                        action_style='success',
                        action_icon='print',
                    )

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
                if submission.requester_id:
                    _send_eform_mailbox_notification(
                        submission=submission,
                        user_ids=[submission.requester_id],
                        subject=f"[ไม่อนุมัติ] {submission.form_type.name} ({submission.submission_no})",
                        body_text=(
                            f"คำขอของท่านไม่ได้รับการอนุมัติ\n"
                            f"เลขที่คำขอ: {submission.submission_no}\n"
                            f"เหตุผล: {comment or 'ไม่อนุมัติ'}"
                        ),
                        action_label='เปิดดูรายละเอียดคำขอ',
                        ref_key=f'eform_rejected:{submission.id}',
                        dedupe_key=f'eform-rejected-{submission.id}',
                        priority='HIGH',
                        action_style='danger',
                        action_icon='cancel',
                    )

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

        # Attendance Memo specific tokens (บันทึกข้อความชี้แจงกรณีสแกนลายมือชื่อ)
        reason_type = str(data_dict.get('reason_type') or '').strip()
        inc_date = str(data_dict.get('incident_date') or '').strip() or data_dict['request_date']
        half_period = str(data_dict.get('half_day_period') or '').strip()
        reason_other = str(data_dict.get('reason_other') or '').strip()

        r1_on = reason_type == 'ลืมสแกนเวลามาปฏิบัติราชการ'
        r2_on = reason_type == 'ลืมสแกนเวลากลับจากปฏิบัติราชการ'
        r3_on = reason_type == 'สแกนเวลาเข้าปฏิบัติราชการแล้วไม่ปรากฏในระบบ'
        r4_on = reason_type == 'สแกนเวลากลับจากปฏิบัติราชการแล้วไม่ปรากฏในระบบ'
        r5_on = reason_type == 'มาสแกนฯ ครึ่งวัน'
        r6_on = reason_type == 'อื่น ๆ'

        dots = '..........................'
        data_dict['cb_r1'] = '[ / ]' if r1_on else '[   ]'
        data_dict['cb_r2'] = '[ / ]' if r2_on else '[   ]'
        data_dict['cb_r3'] = '[ / ]' if r3_on else '[   ]'
        data_dict['cb_r4'] = '[ / ]' if r4_on else '[   ]'
        data_dict['cb_r5'] = '[ / ]' if r5_on else '[   ]'
        data_dict['cb_r6'] = '[ / ]' if r6_on else '[   ]'
        data_dict['r1_date'] = inc_date if r1_on else dots
        data_dict['r2_date'] = inc_date if r2_on else dots
        data_dict['r3_date'] = inc_date if r3_on else dots
        data_dict['r4_date'] = inc_date if r4_on else dots
        data_dict['r5_date'] = inc_date if r5_on else dots
        data_dict['cb_morning'] = '[ / ]' if (r5_on and half_period == 'เช้า') else '[   ]'
        data_dict['cb_afternoon'] = '[ / ]' if (r5_on and half_period == 'บ่าย') else '[   ]'
        data_dict['reason_other_line'] = reason_other if (r6_on or reason_other) else '........................................................................'

        w1_app = submission.approvals.filter(step='WITNESS_1', status='APPROVED').first()
        w2_app = submission.approvals.filter(step='WITNESS_2', status='APPROVED').first()
        data_dict['witness_1_name'] = submission.witness_1_name or data_dict.get('witness_1_name') or '........................................'
        data_dict['witness_2_name'] = submission.witness_2_name or data_dict.get('witness_2_name') or '........................................'
        if w1_app and w1_app.action_at:
            w1_dt = timezone.localtime(w1_app.action_at)
            data_dict['witness_1_ack_note'] = f"(รับทราบในระบบแล้ว {w1_dt.day:02d}/{w1_dt.month:02d}/{w1_dt.year + 543} {w1_dt:%H:%M} น.)"
        else:
            data_dict['witness_1_ack_note'] = "(รอพยานรับทราบในระบบ)"
        if w2_app and w2_app.action_at:
            w2_dt = timezone.localtime(w2_app.action_at)
            data_dict['witness_2_ack_note'] = f"(รับทราบในระบบแล้ว {w2_dt.day:02d}/{w2_dt.month:02d}/{w2_dt.year + 543} {w2_dt:%H:%M} น.)"
        else:
            data_dict['witness_2_ack_note'] = "(รอพยานรับทราบในระบบ)"

        if dir_approval:
            data_dict['director_order_text'] = dir_approval.comment or 'ทราบ\nให้เพิ่มรายงานและหมายเหตุในระบบฯ'
        else:
            data_dict['director_order_text'] = 'ทราบ\nให้เพิ่มรายงานและหมายเหตุในระบบฯ'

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


class EformsUsersListView(APIView):
    """
    GET /api/eforms/users/ -> รายชื่อบุคลากรในระบบสำหรับเลือกเป็นพยาน 1 / พยาน 2 หรือผู้เกี่ยวข้อง
    """
    authentication_classes = [FormStudioJWTAuthentication]
    permission_classes = [AllowAny]

    def get(self, request):
        q = (request.query_params.get('q') or '').strip()
        qs = User.objects.filter(is_active=True).exclude(username__in=['root', 'beebee'])
        if q:
            qs = qs.filter(
                Q(first_name__icontains=q) |
                Q(last_name__icontains=q) |
                Q(username__icontains=q) |
                Q(position__icontains=q) |
                Q(department__icontains=q)
            )
        qs = qs.order_by('first_name', 'last_name', 'id')[:300]
        results = [
            {
                'id': u.id,
                'username': u.username,
                'display_name': _format_user_full_name(u),
                'position': getattr(u, 'position', '') or '',
                'department': getattr(u, 'department', '') or '',
            }
            for u in qs
        ]
        return Response({'results': results})
