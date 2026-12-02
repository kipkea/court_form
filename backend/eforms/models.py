from django.db import models
from django.conf import settings
from django.utils import timezone


class FormCategory(models.Model):
    """
    หมวดหมู่แบบฟอร์ม เช่น การเงิน, ส่วนรวม, สวัสดิการบุคคล, ธุรการ/ทั่วไป ฯลฯ
    Admin สามารถเพิ่ม/ลบ/แก้ไขได้
    """
    code = models.CharField(max_length=60, unique=True, verbose_name="รหัสหมวดหมู่")
    name = models.CharField(max_length=150, verbose_name="ชื่อหมวดหมู่")
    icon = models.CharField(max_length=50, default="folder", verbose_name="ไอคอน Material")
    description = models.TextField(blank=True, default="", verbose_name="คำอธิบาย")
    sort_order = models.IntegerField(default=0, verbose_name="ลำดับการแสดงผล")
    is_active = models.BooleanField(default=True, verbose_name="เปิดใช้งาน")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'eforms_category'
        ordering = ['sort_order', 'id']
        verbose_name = 'หมวดหมู่แบบฟอร์ม'
        verbose_name_plural = 'หมวดหมู่แบบฟอร์ม'

    def __str__(self):
        return f"{self.name} ({self.code})"


class FormType(models.Model):
    """
    ประเภทแบบฟอร์ม กำหนดฟิลด์กรอกข้อมูล (fields_schema) และเทมเพลตสำหรับพิมพ์ (layout_json)
    """
    code = models.CharField(max_length=80, unique=True, verbose_name="รหัสแบบฟอร์ม")
    name = models.CharField(max_length=200, verbose_name="ชื่อแบบฟอร์ม")
    category = models.ForeignKey(
        FormCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='forms',
        verbose_name="หมวดหมู่"
    )
    description = models.TextField(blank=True, default="", verbose_name="คำอธิบายแบบฟอร์ม")

    # การตั้งค่ากระดาษ
    paper_preset = models.CharField(max_length=50, default='A4', verbose_name="ขนาดกระดาษ (A4, A5, etc.)")
    width_mm = models.FloatField(default=210.0, verbose_name="ความกว้างกระดาษ (มม.)")
    height_mm = models.FloatField(default=297.0, verbose_name="ความสูงกระดาษ (มม.)")
    orientation = models.CharField(max_length=20, default='portrait', verbose_name="แนวพิมพ์ (portrait/landscape)")

    # นิยามฟิลด์สำหรับผู้ใช้กรอก (Input Schema)
    # แต่ละฟิลด์: { name, label, type, required, default_value, placeholder, options, group, order }
    fields_schema = models.JSONField(
        default=list,
        blank=True,
        verbose_name="นิยามฟิลด์บันทึกข้อมูล (Fields Schema)"
    )

    # แผนผังหน้าเอกสาร Document Studio (Canvas Elements Schema)
    # รูปแบบเดียวกับ CourtDocumentStudioDialog / court_GDMS
    # { width_mm, height_mm, margins, elements: [...] }
    layout_json = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="โครงสร้างเอกสารพิมพ์ (Document Studio Layout)"
    )

    requires_approval = models.BooleanField(default=False, verbose_name="ต้องผ่านการอนุมัติก่อนพิมพ์")
    requires_witnesses = models.BooleanField(default=False, verbose_name="ต้องมีพยานรับทราบ 2 คนก่อนเสนอ ผอ.")
    is_vehicle_form = models.BooleanField(default=False, verbose_name="เป็นแบบฟอร์มขอใช้รถส่วนกลาง")

    sort_order = models.IntegerField(default=0, verbose_name="ลำดับการแสดงผล")
    is_active = models.BooleanField(default=True, verbose_name="เปิดใช้งาน")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        verbose_name="ผู้สร้างแบบฟอร์ม"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'eforms_formtype'
        ordering = ['sort_order', 'id']
        verbose_name = 'แบบฟอร์ม'
        verbose_name_plural = 'แบบฟอร์มทั้งหมด'

    def __str__(self):
        return f"{self.name} ({self.code})"


class FieldSuggestion(models.Model):
    """
    คลังคำค้นประวัติ (Auto-complete) บันทึกคำที่เคยกรอกในแต่ละช่องโดยอัตโนมัติ
    เพื่อให้ผู้ใช้เลือกใช้งานได้สะดวกรวดเร็ว
    """
    form_code = models.CharField(max_length=80, blank=True, default="", db_index=True, verbose_name="รหัสแบบฟอร์ม (เว้นว่าง = ใช้ร่วมทุกฟอร์ม)")
    field_name = models.CharField(max_length=80, db_index=True, verbose_name="ชื่อฟิลด์ (เช่น purpose, destination, requester_position)")
    value = models.TextField(verbose_name="ข้อความที่บันทึก")
    usage_count = models.IntegerField(default=1, verbose_name="จำนวนครั้งที่ใช้")
    last_used_at = models.DateTimeField(auto_now=True, verbose_name="ใช้งานล่าสุด")

    class Meta:
        db_table = 'eforms_fieldsuggestion'
        unique_together = ('form_code', 'field_name', 'value')
        ordering = ['-usage_count', '-last_used_at']
        verbose_name = 'คำแนะนำประวัติ (Autocomplete Suggestion)'
        verbose_name_plural = 'คำแนะนำประวัติทั้งหมด'

    def __str__(self):
        return f"[{self.field_name}] {self.value[:30]} ({self.usage_count})"


class VehicleType(models.Model):
    """
    ประเภทรถส่วนกลางของศาล เช่น รถตู้, รถกระบะ, รถเก๋ง, รถบรรทุก ๖ ล้อ, รถจักรยานยนต์
    """
    code = models.CharField(max_length=50, unique=True, verbose_name="รหัสประเภทรถ")
    name = models.CharField(max_length=100, verbose_name="ชื่อประเภทรถ")
    icon = models.CharField(max_length=50, default="directions_car", verbose_name="ไอคอน")
    sort_order = models.IntegerField(default=0, verbose_name="ลำดับ")
    is_active = models.BooleanField(default=True, verbose_name="เปิดใช้งาน")

    class Meta:
        db_table = 'eforms_vehicletype'
        ordering = ['sort_order', 'id']
        verbose_name = 'ประเภทรถส่วนกลาง'
        verbose_name_plural = 'ประเภทรถส่วนกลาง'

    def __str__(self):
        return self.name


class Vehicle(models.Model):
    """
    ข้อมูลรถส่วนกลางของศาล
    """
    STATUS_CHOICES = (
        ('AVAILABLE', 'พร้อมใช้งาน'),
        ('IN_USE', 'อยู่ระหว่างใช้งาน'),
        ('MAINTENANCE', 'ซ่อมบำรุง'),
        ('INACTIVE', 'งดใช้งาน'),
    )

    code = models.CharField(max_length=50, unique=True, verbose_name="รหัสยานพาหนะ")
    license_plate = models.CharField(max_length=100, unique=True, verbose_name="หมายเลขทะเบียนรถ")
    vehicle_type = models.ForeignKey(
        VehicleType,
        on_delete=models.PROTECT,
        related_name='vehicles',
        verbose_name="ประเภทรถ"
    )
    brand = models.CharField(max_length=100, verbose_name="ยี่ห้อ")
    model = models.CharField(max_length=100, blank=True, default="", verbose_name="รุ่น")
    color = models.CharField(max_length=60, blank=True, default="", verbose_name="สี")
    fuel_type = models.CharField(max_length=60, default="ดีเซล", verbose_name="ประเภทน้ำมันเชื้อเพลิง")
    current_mileage = models.FloatField(default=0.0, verbose_name="เลขไมล์ปัจจุบัน (กม.)")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='AVAILABLE', verbose_name="สถานะรถ")
    notes = models.TextField(blank=True, default="", verbose_name="หมายเหตุ")
    is_active = models.BooleanField(default=True, verbose_name="เปิดใช้งาน")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'eforms_vehicle'
        ordering = ['vehicle_type__sort_order', 'license_plate']
        verbose_name = 'รถส่วนกลาง'
        verbose_name_plural = 'ทะเบียนรถส่วนกลางทั้งหมด'

    def __str__(self):
        return f"{self.license_plate} ({self.brand} {self.model})"


class Driver(models.Model):
    """
    พนักงานขับรถส่วนกลาง
    """
    code = models.CharField(max_length=50, unique=True, verbose_name="รหัสพนักงาน")
    full_name = models.CharField(max_length=150, verbose_name="ชื่อ-สกุลพนักงานขับรถ")
    phone_number = models.CharField(max_length=50, blank=True, default="", verbose_name="เบอร์โทรศัพท์")
    is_active = models.BooleanField(default=True, verbose_name="เปิดใช้งาน")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'eforms_driver'
        ordering = ['full_name']
        verbose_name = 'พนักงานขับรถ'
        verbose_name_plural = 'พนักงานขับรถทั้งหมด'

    def __str__(self):
        return self.full_name


class FormSubmission(models.Model):
    """
    รายการบันทึกแบบฟอร์มและการขออนุญาต (Submission Record)
    """
    STATUS_CHOICES = (
        ('DRAFT', 'ร่างคำขอ'),
        ('PENDING_WITNESSES', 'รอพยานรับทราบ (2 คน)'),
        ('PENDING_DIRECTOR', 'รอ ผอ. อนุมัติ/พิจารณา'),
        ('PENDING_CHIEF', 'เสนอ ผอ. แล้ว รอหัวหน้าศาลอนุมัติ'),
        ('APPROVED', 'อนุมัติเรียบร้อย'),
        ('REJECTED', 'ไม่อนุมัติ'),
        ('COMPLETED', 'เสร็จสิ้นภารกิจ (บันทึกไมล์/น้ำมันแล้ว)'),
        ('CANCELLED', 'ยกเลิกคำขอ'),
    )

    submission_no = models.CharField(max_length=60, unique=True, verbose_name="เลขที่คำขอ")
    form_type = models.ForeignKey(
        FormType,
        on_delete=models.PROTECT,
        related_name='submissions',
        verbose_name="แบบฟอร์ม"
    )

    # ข้อมูลผู้ขอ
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        verbose_name="ผู้ยื่นคำขอ"
    )
    requester_username = models.CharField(max_length=150, blank=True, default="")
    requester_name = models.CharField(max_length=200, verbose_name="ชื่อ-สกุลผู้ขอ")
    requester_position = models.CharField(max_length=150, blank=True, default="", verbose_name="ตำแหน่ง")
    requester_department = models.CharField(max_length=150, blank=True, default="", verbose_name="กลุ่มงาน/ส่วนงาน")

    # ข้อมูลไดนามิกทุกช่องที่กรอก (JSON Key-Value)
    values = models.JSONField(default=dict, blank=True, verbose_name="ข้อมูลแบบฟอร์ม")

    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='DRAFT', verbose_name="สถานะ")

    # ฟิลด์เฉพาะกรณีขอใช้รถส่วนกลาง
    is_out_of_jurisdiction = models.BooleanField(
        default=False,
        verbose_name="ออกนอกเขตอำนาจศาล (ต้องเสนอ ผอ. ถึงหัวหน้าศาล)"
    )
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        verbose_name="รถคันที่ได้รับอนุญาต/จัดให้"
    )
    vehicle_type = models.ForeignKey(
        VehicleType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        verbose_name="ประเภทรถที่ขอ"
    )
    driver = models.ForeignKey(
        Driver,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        verbose_name="พนักงานขับรถที่มอบหมาย"
    )

    departure_time = models.DateTimeField(null=True, blank=True, verbose_name="วัน-เวลาที่ขอเดินทาง")
    return_time = models.DateTimeField(null=True, blank=True, verbose_name="วัน-เวลาที่ขอกลับ")
    destination_summary = models.TextField(blank=True, default="", verbose_name="สถานที่ไปปฏิบัติราชการ")
    purpose_summary = models.TextField(blank=True, default="", verbose_name="วัตถุประสงค์การขอใช้รถ")
    passenger_count = models.IntegerField(default=1, verbose_name="จำนวนผู้โดยสาร")

    # ฟิลด์พยาน 2 คน (เช่น บันทึกข้อความชี้แจงกรณีลงเวลาปฏิบัติราชการ)
    witness_1 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        verbose_name="พยานคนที่ 1"
    )
    witness_1_name = models.CharField(max_length=200, blank=True, default="", verbose_name="ชื่อ-สกุลพยานคนที่ 1")
    witness_2 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        verbose_name="พยานคนที่ 2"
    )
    witness_2_name = models.CharField(max_length=200, blank=True, default="", verbose_name="ชื่อ-สกุลพยานคนที่ 2")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="วันที่ยื่นคำขอ")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'eforms_submission'
        ordering = ['-created_at']
        verbose_name = 'รายการคำขอแบบฟอร์ม'
        verbose_name_plural = 'รายการคำขอแบบฟอร์มทั้งหมด'

    def __str__(self):
        return f"{self.submission_no} - {self.form_type.name} ({self.requester_name})"


class FormApproval(models.Model):
    """
    บันทึกการพิจารณา / อนุมัติคำขอ
    - ในเขตอำนาจศาล: DIRECTOR อนุมัติโดยตรง
    - นอกเขตอำนาจศาล: DIRECTOR (เห็นควรอนุญาต/เสนอ) -> CHIEF_JUDGE (อนุมัติ)
    """
    STEP_CHOICES = (
        ('WITNESS_1', 'พยานคนที่ 1'),
        ('WITNESS_2', 'พยานคนที่ 2'),
        ('DIRECTOR', 'ผู้อำนวยการฯ'),
        ('CHIEF_JUDGE', 'ผู้พิพากษาหัวหน้าศาล'),
    )
    STATUS_CHOICES = (
        ('PENDING', 'รอพิจารณา'),
        ('APPROVED', 'อนุมัติ / เห็นชอบ'),
        ('REJECTED', 'ไม่อนุมัติ'),
    )

    submission = models.ForeignKey(
        FormSubmission,
        on_delete=models.CASCADE,
        related_name='approvals',
        verbose_name="คำขอแบบฟอร์ม"
    )
    step = models.CharField(max_length=20, choices=STEP_CHOICES, verbose_name="ขั้นตอนพิจารณา")
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        verbose_name="ผู้อนุมัติ"
    )
    approver_username = models.CharField(max_length=150, blank=True, default="")
    approver_name = models.CharField(max_length=200, blank=True, default="", verbose_name="ชื่อผู้อนุมัติ")
    approver_position = models.CharField(max_length=150, blank=True, default="", verbose_name="ตำแหน่งผู้อนุมัติ")
    approver_role = models.CharField(max_length=100, blank=True, default="", verbose_name="บทบาท")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING', verbose_name="ผลการพิจารณา")
    comment = models.TextField(blank=True, default="", verbose_name="ความเห็น/คำสั่ง")

    assigned_vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        verbose_name="รถที่จัดให้"
    )
    assigned_driver = models.ForeignKey(
        Driver,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        verbose_name="พนักงานขับรถที่จัดให้"
    )

    action_at = models.DateTimeField(null=True, blank=True, verbose_name="วัน-เวลาที่ลงนาม")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'eforms_approval'
        ordering = ['id']
        verbose_name = 'ประวัติการอนุมัติคำขอ'
        verbose_name_plural = 'ประวัติการอนุมัติคำขอทั้งหมด'

    def __str__(self):
        return f"{self.submission.submission_no} [{self.step}] {self.status}"


class VehicleTrip(models.Model):
    """
    บันทึกประวัติการเดินทางจริง เลขไมล์ และระยะทาง
    สอดคล้องกับส่วนท้ายของแบบฟอร์ม "ใบอนุญาตใช้รถส่วนกลาง"
    """
    submission = models.OneToOneField(
        FormSubmission,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='trip',
        verbose_name="อ้างอิงคำขอ"
    )
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.PROTECT,
        related_name='trips',
        verbose_name="รถส่วนกลาง"
    )
    driver = models.ForeignKey(
        Driver,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='trips',
        verbose_name="พนักงานขับรถ"
    )

    start_mileage = models.FloatField(default=0.0, verbose_name="เลขไมล์ก่อนเดินทาง (กม.)")
    end_mileage = models.FloatField(null=True, blank=True, verbose_name="เลขไมล์เมื่อกลับถึง (กม.)")
    total_distance = models.FloatField(default=0.0, verbose_name="ระยะทางรวม (กม.)")

    actual_departure_time = models.DateTimeField(null=True, blank=True, verbose_name="เวลาออกเดินทางจริง")
    actual_return_time = models.DateTimeField(null=True, blank=True, verbose_name="เวลากลับถึงจริง")

    route_summary = models.TextField(blank=True, default="", verbose_name="เส้นทาง/สถานที่ปฏิบัติงานจริง")
    certified_by_driver = models.BooleanField(default=False, verbose_name="พนักงานขับรถรับรองเส้นทาง")
    certified_by_requester = models.BooleanField(default=False, verbose_name="ผู้ขอใช้รถรับรองเส้นทาง")
    notes = models.TextField(blank=True, default="", verbose_name="หมายเหตุการเดินทาง")
    is_completed = models.BooleanField(default=False, verbose_name="สิ้นสุดการเดินทาง")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'eforms_vehicletrip'
        ordering = ['-created_at']
        verbose_name = 'ประวัติการใช้รถและระยะทาง (Trip Log)'
        verbose_name_plural = 'ประวัติการใช้รถและระยะทางทั้งหมด'

    def __str__(self):
        return f"{self.vehicle.license_plate} ({self.start_mileage} -> {self.end_mileage or '...'} กม.)"


class FuelLog(models.Model):
    """
    บันทึกประวัติการเติมน้ำมันเชื้อเพลิง
    """
    trip = models.ForeignKey(
        VehicleTrip,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='fuel_logs',
        verbose_name="การเดินทางที่เกี่ยวข้อง"
    )
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name='fuel_logs',
        verbose_name="รถส่วนกลาง"
    )
    fill_date = models.DateField(default=timezone.now, verbose_name="วันที่เติม")
    station_name = models.CharField(max_length=150, blank=True, default="", verbose_name="สถานีบริการน้ำมัน")
    fuel_type = models.CharField(max_length=60, blank=True, default="ดีเซล", verbose_name="ประเภทน้ำมัน")
    liters = models.FloatField(default=0.0, verbose_name="ปริมาณน้ำมัน (ลิตร)")
    amount_baht = models.FloatField(default=0.0, verbose_name="จำนวนเงิน (บาท)")
    receipt_number = models.CharField(max_length=100, blank=True, default="", verbose_name="เลขที่ใบเสร็จ")
    mileage_at_fill = models.FloatField(default=0.0, verbose_name="เลขไมล์ขณะเติม (กม.)")
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        verbose_name="ผู้บันทึก"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'eforms_fuellog'
        ordering = ['-fill_date', '-id']
        verbose_name = 'ประวัติการเติมน้ำมัน (Fuel Log)'
        verbose_name_plural = 'ประวัติการเติมน้ำมันทั้งหมด'

    def __str__(self):
        return f"{self.vehicle.license_plate} - {self.liters} ลิตร ({self.amount_baht} บาท)"
