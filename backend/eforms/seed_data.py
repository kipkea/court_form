"""
Seed initial data for eForms system:
- Form Categories
- Vehicle Types
- Default Court Vehicles
- Default Drivers
- Standard FormType for 'ใบอนุญาตใช้รถส่วนกลาง' with Document Studio layout_json
- Autocomplete Field Suggestions
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from eforms.models import (
    FormCategory, FormType, VehicleType, Vehicle, Driver, FieldSuggestion
)


def seed_categories():
    categories_data = [
        {
            'code': 'VEHICLE',
            'name': 'งานยานพาหนะ / ยานพาหนะส่วนกลาง',
            'icon': 'directions_car',
            'description': 'แบบฟอร์มขอใช้รถส่วนกลาง บันทึกเลขไมล์ และน้ำมันเชื้อเพลิง',
            'sort_order': 1,
        },
        {
            'code': 'FINANCE',
            'name': 'งานการเงินและบัญชี',
            'icon': 'account_balance_wallet',
            'description': 'แบบฟอร์มขออนุมัติเบิกจ่าย ยืมเงินทดรองจ่าย และใบสำคัญรับเงิน',
            'sort_order': 2,
        },
        {
            'code': 'WELFARE',
            'name': 'สวัสดิการบุคลากร',
            'icon': 'favorite',
            'description': 'แบบฟอร์มขอรับสวัสดิการ ขอใช้ห้องพัก/สถานที่ และกิจกรรมภายในศาล',
            'sort_order': 3,
        },
        {
            'code': 'ADMIN',
            'name': 'งานธุรการและสารบรรณ',
            'icon': 'description',
            'description': 'แบบฟอร์มขอใช้วัสดุอุปกรณ์ งานพิมพ์ และงานทั่วไป',
            'sort_order': 4,
        },
        {
            'code': 'GENERAL',
            'name': 'งานบริการส่วนรวม / อื่นๆ',
            'icon': 'apps',
            'description': 'แบบฟอร์มเบ็ดเตล็ดและงานบริการส่วนกลาง',
            'sort_order': 5,
        },
    ]

    for cat in categories_data:
        obj, created = FormCategory.objects.update_or_create(
            code=cat['code'],
            defaults=cat
        )
        print(f"[{'Created' if created else 'Updated'}] Category: {obj.name}")


def seed_vehicle_types():
    types_data = [
        {'code': 'VAN', 'name': 'รถตู้', 'icon': 'airport_shuttle', 'sort_order': 1},
        {'code': 'PICKUP', 'name': 'รถกระบะ', 'icon': 'local_shipping', 'sort_order': 2},
        {'code': 'SEDAN', 'name': 'รถเก๋ง', 'icon': 'directions_car', 'sort_order': 3},
        {'code': 'TRUCK', 'name': 'รถบรรทุก ๖ ล้อ', 'icon': 'fire_truck', 'sort_order': 4},
        {'code': 'MOTORCYCLE', 'name': 'รถจักรยานยนต์', 'icon': 'two_wheeler', 'sort_order': 5},
    ]
    for vt in types_data:
        obj, created = VehicleType.objects.update_or_create(
            code=vt['code'],
            defaults=vt
        )
        print(f"[{'Created' if created else 'Updated'}] VehicleType: {obj.name}")


def seed_vehicles():
    pickup = VehicleType.objects.get(code='PICKUP')
    van = VehicleType.objects.get(code='VAN')
    sedan = VehicleType.objects.get(code='SEDAN')
    moto = VehicleType.objects.get(code='MOTORCYCLE')

    vehicles_data = [
        {
            'code': 'VEH-01',
            'license_plate': '40-0199 เชียงใหม่',
            'vehicle_type': pickup,
            'brand': 'Toyota',
            'model': 'Hilux Revo',
            'color': 'บรอนซ์เงิน',
            'fuel_type': 'ดีเซล',
            'current_mileage': 85240.0,
            'status': 'AVAILABLE',
            'notes': 'รถกระบะส่วนกลาง ประจำศาลแขวงเชียงดาว',
        },
        {
            'code': 'VEH-02',
            'license_plate': 'นข-5544 เชียงใหม่',
            'vehicle_type': van,
            'brand': 'Toyota',
            'model': 'Commuter',
            'color': 'ขาว',
            'fuel_type': 'ดีเซล',
            'current_mileage': 124310.0,
            'status': 'AVAILABLE',
            'notes': 'รถตู้โดยสาร 11 ที่นั่ง ประจำศาลแขวงเชียงดาว',
        },
        {
            'code': 'VEH-03',
            'license_plate': 'กข-1234 เชียงใหม่',
            'vehicle_type': sedan,
            'brand': 'Toyota',
            'model': 'Corolla Altis',
            'color': 'บรอนซ์ทอง',
            'fuel_type': 'แก๊สโซฮอล์ 95',
            'current_mileage': 65120.0,
            'status': 'AVAILABLE',
            'notes': 'รถเก๋งประจำศาล',
        },
        {
            'code': 'VEH-04',
            'license_plate': '1กข-9999 เชียงใหม่',
            'vehicle_type': moto,
            'brand': 'Honda',
            'model': 'Wave 110i',
            'color': 'ดำ-แดง',
            'fuel_type': 'แก๊สโซฮอล์ 91',
            'current_mileage': 12450.0,
            'status': 'AVAILABLE',
            'notes': 'รถจักรยานยนต์ส่งหมาย/เอกสารด่วน',
        },
    ]

    for v in vehicles_data:
        obj, created = Vehicle.objects.update_or_create(
            code=v['code'],
            defaults=v
        )
        print(f"[{'Created' if created else 'Updated'}] Vehicle: {obj.license_plate}")


def seed_drivers():
    drivers_data = [
        {'code': 'DRV-01', 'full_name': 'นายชาญชัย มุ่งมั่น', 'phone_number': '081-234-5678'},
        {'code': 'DRV-02', 'full_name': 'นายสมศักดิ์ ขับขี่ดี', 'phone_number': '089-876-5432'},
    ]
    for d in drivers_data:
        obj, created = Driver.objects.update_or_create(
            code=d['code'],
            defaults=d
        )
        print(f"[{'Created' if created else 'Updated'}] Driver: {obj.full_name}")


def seed_vehicle_request_form():
    cat = FormCategory.objects.get(code='VEHICLE')

    fields_schema = [
        {'name': 'requester_name', 'label': 'ข้าพเจ้า (ชื่อ-สกุล)', 'type': 'text', 'required': True, 'order': 1, 'group': 'ผู้ขอ'},
        {'name': 'requester_position', 'label': 'ตำแหน่ง', 'type': 'text', 'required': True, 'order': 2, 'group': 'ผู้ขอ'},
        {'name': 'vehicle_type_name', 'label': 'ประเภทรถที่ขอ', 'type': 'select', 'options': ['รถตู้', 'รถกระบะ', 'รถเก๋ง', 'รถบรรทุก ๖ ล้อ', 'รถจักรยานยนต์'], 'required': True, 'order': 3, 'group': 'รายละเอียดการขอ'},
        {'name': 'destination_1', 'label': 'ไปปฏิบัติราชการ ณ ที่ (1)', 'type': 'text', 'required': True, 'order': 4, 'group': 'รายละเอียดการขอ'},
        {'name': 'purpose_1', 'label': 'เพื่อ (วัตถุประสงค์ 1)', 'type': 'text', 'required': True, 'order': 5, 'group': 'รายละเอียดการขอ'},
        {'name': 'destination_2', 'label': 'ไปปฏิบัติราชการ ณ ที่ (2)', 'type': 'text', 'required': False, 'order': 6, 'group': 'รายละเอียดการขอ'},
        {'name': 'purpose_2', 'label': 'เพื่อ (วัตถุประสงค์ 2)', 'type': 'text', 'required': False, 'order': 7, 'group': 'รายละเอียดการขอ'},
        {'name': 'destination_3', 'label': 'ไปปฏิบัติราชการ ณ ที่ (3)', 'type': 'text', 'required': False, 'order': 8, 'group': 'รายละเอียดการขอ'},
        {'name': 'purpose_3', 'label': 'เพื่อ (วัตถุประสงค์ 3)', 'type': 'text', 'required': False, 'order': 9, 'group': 'รายละเอียดการขอ'},
        {'name': 'passenger_count', 'label': 'มีคนนั่ง (คน)', 'type': 'number', 'required': True, 'default_value': '1', 'order': 10, 'group': 'กำหนดการ'},
        {'name': 'passengers_detail', 'label': 'รายชื่อผู้ร่วมเดินทาง', 'type': 'multiline', 'required': False, 'order': 11, 'group': 'กำหนดการ'},
        {'name': 'departure_date', 'label': 'วันที่ออกเดินทาง', 'type': 'date', 'required': True, 'order': 12, 'group': 'กำหนดการ'},
        {'name': 'departure_time', 'label': 'เวลาออกเดินทาง', 'type': 'time', 'required': True, 'order': 13, 'group': 'กำหนดการ'},
        {'name': 'return_date', 'label': 'ถึงวันที่', 'type': 'date', 'required': True, 'order': 14, 'group': 'กำหนดการ'},
        {'name': 'return_time', 'label': 'เวลากลับถึง', 'type': 'time', 'required': True, 'order': 15, 'group': 'กำหนดการ'},
        {'name': 'is_out_of_jurisdiction', 'label': 'ออกนอกเขตอำนาจศาล (ต้องเสนอ ผอ. ถึงหัวหน้าศาล)', 'type': 'checkbox', 'required': False, 'order': 16, 'group': 'การอนุมัติ'},
        {'name': 'request_date', 'label': 'วันที่ยื่นคำขอ', 'type': 'date', 'required': True, 'order': 17, 'group': 'การอนุมัติ'},
        {'name': 'assigned_plate', 'label': 'หมายเลขทะเบียนรถที่จัดให้', 'type': 'text', 'required': False, 'order': 18, 'group': 'การอนุมัติ'},
        {'name': 'assigned_driver', 'label': 'พนักงานขับรถที่มอบหมาย', 'type': 'text', 'required': False, 'order': 19, 'group': 'การอนุมัติ'},
        {'name': 'director_name', 'label': 'ชื่อ ผอ. / ผู้มีอำนาจสั่งการ', 'type': 'text', 'required': False, 'order': 20, 'group': 'การอนุมัติ'},
        {'name': 'director_position', 'label': 'ตำแหน่ง ผอ.', 'type': 'text', 'required': False, 'order': 21, 'group': 'การอนุมัติ'},
        {'name': 'chief_judge_name', 'label': 'ชื่อผู้พิพากษาหัวหน้าศาล', 'type': 'text', 'required': False, 'order': 22, 'group': 'การอนุมัติ'},
        {'name': 'chief_judge_position', 'label': 'ตำแหน่งหัวหน้าศาล', 'type': 'text', 'required': False, 'order': 23, 'group': 'การอนุมัติ'},
        {'name': 'start_mileage', 'label': 'เลขระยะทางก่อนออกเดินทาง (กม.)', 'type': 'number', 'required': False, 'order': 24, 'group': 'บันทึกการเดินทาง'},
        {'name': 'end_mileage', 'label': 'เลขระยะทางเมื่อกลับถึง (กม.)', 'type': 'number', 'required': False, 'order': 25, 'group': 'บันทึกการเดินทาง'},
        {'name': 'total_distance', 'label': 'ระยะทางรวม (กม.)', 'type': 'number', 'required': False, 'order': 26, 'group': 'บันทึกการเดินทาง'},
        {'name': 'fuel_used_liters', 'label': 'ใช้น้ำมันเชื้อเพลิงไปจำนวน (ลิตร)', 'type': 'number', 'required': False, 'order': 27, 'group': 'บันทึกการเดินทาง'},
    ]

    # Document Studio Canvas Layout (Standard CourtDocumentStudioDialog schema, 1:1 PDF)
    studio_elements = [
        # Header
        {
            'id': 'el_title',
            'key': 'title',
            'label': 'ชื่อแบบฟอร์ม',
            'type': 'static_text',
            'field_type': 'static_text',
            'page': 1,
            'x': 20.0, 'y': 14.0, 'w': 170.0, 'h': 10.0,
            'x_mm': 20.0, 'y_mm': 14.0, 'width_mm': 170.0, 'height_mm': 10.0,
            'text': 'ใบอนุญาตใช้รถส่วนกลาง',
            'default_value': 'ใบอนุญาตใช้รถส่วนกลาง',
            'font_size': 20.0, 'bold': True, 'font_bold': True, 'align': 'center',
        },
        {
            'id': 'el_court_name',
            'key': 'court_name',
            'label': 'ชื่อศาล',
            'type': 'static_text',
            'field_type': 'static_text',
            'page': 1,
            'x': 20.0, 'y': 23.0, 'w': 170.0, 'h': 7.0,
            'x_mm': 20.0, 'y_mm': 23.0, 'width_mm': 170.0, 'height_mm': 7.0,
            'text': 'สำนักงานประจำศาลแขวงเชียงดาว',
            'default_value': 'สำนักงานประจำศาลแขวงเชียงดาว',
            'font_size': 16.0, 'bold': True, 'font_bold': True, 'align': 'center',
        },
        {
            'id': 'el_date',
            'key': 'request_date',
            'label': 'วันที่ยื่นคำขอ',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 100.0, 'y': 31.0, 'w': 90.0, 'h': 7.0,
            'x_mm': 100.0, 'y_mm': 31.0, 'width_mm': 90.0, 'height_mm': 7.0,
            'text': 'วันที่ {{request_date}}',
            'default_value': 'วันที่ {{request_date}}',
            'font_size': 15.5, 'bold': False, 'font_bold': False, 'align': 'right',
        },
        {
            'id': 'el_to_person',
            'key': 'approval_to_person',
            'label': 'เรียน',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 20.0, 'y': 38.0, 'w': 170.0, 'h': 7.0,
            'x_mm': 20.0, 'y_mm': 38.0, 'width_mm': 170.0, 'height_mm': 7.0,
            'text': '**เรียน**  {{approval_to_person}}',
            'default_value': '**เรียน**  {{approval_to_person}}',
            'font_size': 16.0, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        # Requester Intro
        {
            'id': 'el_intro',
            'key': 'requester_info',
            'label': 'ข้อมูลผู้ขออนุญาต',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 20.0, 'y': 46.0, 'w': 170.0, 'h': 8.0,
            'x_mm': 20.0, 'y_mm': 46.0, 'width_mm': 170.0, 'height_mm': 8.0,
            'indent_mm': 15.0, 'first_line_indent_mm': 15.0,
            'text': 'ข้าพเจ้า  **{{requester_name}}**  ตำแหน่ง  {{requester_position}}  {{requester_department}}',
            'default_value': 'ข้าพเจ้า  **{{requester_name}}**  ตำแหน่ง  {{requester_position}}  {{requester_department}}',
            'font_size': 15.5, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        # Vehicle type selection line
        {
            'id': 'el_vehicle_types',
            'key': 'vehicle_types',
            'label': 'ประเภทรถส่วนกลาง',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 20.0, 'y': 54.0, 'w': 170.0, 'h': 8.0,
            'x_mm': 20.0, 'y_mm': 54.0, 'width_mm': 170.0, 'height_mm': 8.0,
            'text': 'ขออนุญาตใช้รถส่วนกลาง ประเภท  {{cb_van}} รถตู้   {{cb_pickup}} รถกระบะ   {{cb_sedan}} รถเก๋ง   {{cb_truck}} รถบรรทุก ๖ ล้อ   {{cb_moto}} รถจักรยานยนต์',
            'default_value': 'ขออนุญาตใช้รถส่วนกลาง ประเภท  {{cb_van}} รถตู้   {{cb_pickup}} รถกระบะ   {{cb_sedan}} รถเก๋ง   {{cb_truck}} รถบรรทุก ๖ ล้อ   {{cb_moto}} รถจักรยานยนต์',
            'font_size': 15.0, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        # Destinations and purposes
        {
            'id': 'el_dest_1',
            'key': 'destination_1',
            'label': 'สถานที่ไปปฏิบัติราชการ (๑)',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 20.0, 'y': 63.0, 'w': 170.0, 'h': 7.0,
            'x_mm': 20.0, 'y_mm': 63.0, 'width_mm': 170.0, 'height_mm': 7.0,
            'text': 'ไปปฏิบัติราชการ ณ ที่  (๑)  **{{destination_1}}**',
            'default_value': 'ไปปฏิบัติราชการ ณ ที่  (๑)  **{{destination_1}}**',
            'font_size': 15.5, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        {
            'id': 'el_purp_1',
            'key': 'purpose_1',
            'label': 'เพื่อ (๑)',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 32.0, 'y': 70.0, 'w': 158.0, 'h': 7.0,
            'x_mm': 32.0, 'y_mm': 70.0, 'width_mm': 158.0, 'height_mm': 7.0,
            'text': 'เพื่อ  {{purpose_1}}',
            'default_value': 'เพื่อ  {{purpose_1}}',
            'font_size': 15.5, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        {
            'id': 'el_dest_2',
            'key': 'destination_2',
            'label': 'สถานที่ไปปฏิบัติราชการ (๒)',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 20.0, 'y': 77.0, 'w': 170.0, 'h': 7.0,
            'x_mm': 20.0, 'y_mm': 77.0, 'width_mm': 170.0, 'height_mm': 7.0,
            'text': '                              (๒)  {{destination_2}}',
            'default_value': '                              (๒)  {{destination_2}}',
            'font_size': 15.5, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        {
            'id': 'el_purp_2',
            'key': 'purpose_2',
            'label': 'เพื่อ (๒)',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 32.0, 'y': 84.0, 'w': 158.0, 'h': 7.0,
            'x_mm': 32.0, 'y_mm': 84.0, 'width_mm': 158.0, 'height_mm': 7.0,
            'text': 'เพื่อ  {{purpose_2}}',
            'default_value': 'เพื่อ  {{purpose_2}}',
            'font_size': 15.5, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        {
            'id': 'el_dest_3',
            'key': 'destination_3',
            'label': 'สถานที่ไปปฏิบัติราชการ (๓)',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 20.0, 'y': 91.0, 'w': 170.0, 'h': 7.0,
            'x_mm': 20.0, 'y_mm': 91.0, 'width_mm': 170.0, 'height_mm': 7.0,
            'text': '                              (๓)  {{destination_3}}',
            'default_value': '                              (๓)  {{destination_3}}',
            'font_size': 15.5, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        {
            'id': 'el_purp_3',
            'key': 'purpose_3',
            'label': 'เพื่อ (๓)',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 32.0, 'y': 98.0, 'w': 158.0, 'h': 7.0,
            'x_mm': 32.0, 'y_mm': 98.0, 'width_mm': 158.0, 'height_mm': 7.0,
            'text': 'เพื่อ  {{purpose_3}}',
            'default_value': 'เพื่อ  {{purpose_3}}',
            'font_size': 15.5, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        # Schedule and passenger
        {
            'id': 'el_sched',
            'key': 'schedule',
            'label': 'กำหนดวัน-เวลา และจำนวนผู้โดยสาร',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 20.0, 'y': 106.0, 'w': 170.0, 'h': 10.0,
            'x_mm': 20.0, 'y_mm': 106.0, 'width_mm': 170.0, 'height_mm': 10.0,
            'text': 'มีคนนั่ง  {{passenger_count}}  คน   ในวันที่  {{departure_date}}  เวลา  {{departure_time}}  น.   ถึงวันที่  {{return_date}}  เวลา  {{return_time}}  น.',
            'default_value': 'มีคนนั่ง  {{passenger_count}}  คน   ในวันที่  {{departure_date}}  เวลา  {{departure_time}}  น.   ถึงวันที่  {{return_date}}  เวลา  {{return_time}}  น.',
            'font_size': 15.0, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        # Requester signature
        {
            'id': 'el_req_sig',
            'key': 'requester_signature',
            'label': 'ลายมือชื่อผู้ขออนุญาต',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 95.0, 'y': 119.0, 'w': 95.0, 'h': 22.0,
            'x_mm': 95.0, 'y_mm': 119.0, 'width_mm': 95.0, 'height_mm': 22.0,
            'text': '(ลงชื่อ)...................................................ผู้ขออนุญาต\n( {{requester_name}} )\nตำแหน่ง {{requester_position}}\nวันที่ {{request_date}}',
            'default_value': '(ลงชื่อ)...................................................ผู้ขออนุญาต\n( {{requester_name}} )\nตำแหน่ง {{requester_position}}\nวันที่ {{request_date}}',
            'font_size': 14.5, 'bold': False, 'font_bold': False, 'align': 'center',
        },
        # Separator Line 1
        {
            'id': 'el_line_1',
            'key': 'line_1',
            'label': 'เส้นคั่นส่วนอนุมัติ',
            'type': 'line',
            'field_type': 'line',
            'page': 1,
            'x': 20.0, 'y': 144.0, 'w': 170.0, 'h': 1.0,
            'x_mm': 20.0, 'y_mm': 144.0, 'width_mm': 170.0, 'height_mm': 1.0,
            'text': '', 'default_value': '', 'font_size': 12.0, 'bold': False, 'align': 'left',
        },
        # Director Review Block (Left)
        {
            'id': 'el_dir_block',
            'key': 'director_block',
            'label': 'ความเห็นผู้อำนวยการฯ',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 20.0, 'y': 148.0, 'w': 82.0, 'h': 42.0,
            'x_mm': 20.0, 'y_mm': 148.0, 'width_mm': 82.0, 'height_mm': 42.0,
            'text': '**ความเห็น / การจัดรถ**\nเห็นควรจัดรถหมายเลขทะเบียน **{{assigned_plate}}**\nมอบหมายให้ **{{assigned_driver}}** เป็นพนักงานขับรถ\n\n(ลงชื่อ)...................................................\n( {{director_name}} )\n{{director_position}}',
            'default_value': '**ความเห็น / การจัดรถ**\nเห็นควรจัดรถหมายเลขทะเบียน **{{assigned_plate}}**\nมอบหมายให้ **{{assigned_driver}}** เป็นพนักงานขับรถ\n\n(ลงชื่อ)...................................................\n( {{director_name}} )\n{{director_position}}',
            'font_size': 14.0, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        # Chief Judge Order Block (Right)
        {
            'id': 'el_chief_block',
            'key': 'chief_judge_block',
            'label': 'คำสั่งผู้มีอำนาจอนุญาต',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 108.0, 'y': 148.0, 'w': 82.0, 'h': 42.0,
            'x_mm': 108.0, 'y_mm': 148.0, 'width_mm': 82.0, 'height_mm': 42.0,
            'text': '**คำสั่งผู้มีอำนาจอนุญาต**\n{{cb_approved}} อนุญาตให้นำรถไปใช้ราชการได้ตามที่ขอ\n{{cb_rejected}} ไม่อนุมัติ  {{approval_comment}}\n\n(ลงชื่อ)...................................................\n( {{approver_final_name}} )\n{{approver_final_position}}',
            'default_value': '**คำสั่งผู้มีอำนาจอนุญาต**\n{{cb_approved}} อนุญาตให้นำรถไปใช้ราชการได้ตามที่ขอ\n{{cb_rejected}} ไม่อนุมัติ  {{approval_comment}}\n\n(ลงชื่อ)...................................................\n( {{approver_final_name}} )\n{{approver_final_position}}',
            'font_size': 14.0, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        # Separator Line 2
        {
            'id': 'el_line_2',
            'key': 'line_2',
            'label': 'เส้นคั่นส่วนรับรองระยะทาง',
            'type': 'line',
            'field_type': 'line',
            'page': 1,
            'x': 20.0, 'y': 194.0, 'w': 170.0, 'h': 1.0,
            'x_mm': 20.0, 'y_mm': 194.0, 'width_mm': 170.0, 'height_mm': 1.0,
            'text': '', 'default_value': '', 'font_size': 12.0, 'bold': False, 'align': 'left',
        },
        # Trip Certification Statement
        {
            'id': 'el_trip_cert',
            'key': 'trip_cert',
            'label': 'ข้อความรับรองการใช้เส้นทาง',
            'type': 'static_text',
            'field_type': 'static_text',
            'page': 1,
            'x': 20.0, 'y': 197.0, 'w': 170.0, 'h': 8.0,
            'x_mm': 20.0, 'y_mm': 197.0, 'width_mm': 170.0, 'height_mm': 8.0,
            'text': '**รับรองการใช้เส้นทางไปปฏิบัติราชการ** (พนักงานขับรถและผู้ใช้รถขอรับรองว่าได้ปฏิบัติราชการตามวันและสถานที่ดังกล่าวจริง)',
            'default_value': '**รับรองการใช้เส้นทางไปปฏิบัติราชการ** (พนักงานขับรถและผู้ใช้รถขอรับรองว่าได้ปฏิบัติราชการตามวันและสถานที่ดังกล่าวจริง)',
            'font_size': 14.5, 'bold': False, 'font_bold': False, 'align': 'left',
        },
        # Mileage & Fuel Table
        {
            'id': 'el_trip_table',
            'key': 'trip_table',
            'label': 'ตารางบันทึกระยะทางและน้ำมัน',
            'type': 'table',
            'field_type': 'table',
            'page': 1,
            'x': 20.0, 'y': 206.0, 'w': 170.0, 'h': 36.0,
            'x_mm': 20.0, 'y_mm': 206.0, 'width_mm': 170.0, 'height_mm': 36.0,
            'tableData': [
                ['รายการบันทึกระยะทางและน้ำมันเชื้อเพลิง', 'ตัวเลข / รายละเอียด'],
                ['ระยะทางเริ่มต้น (เลข กม./ไมล์ ก่อนออกเดินทาง)', '{{start_mileage}} กิโลเมตร'],
                ['กลับถึงสำนักงานศาลฯ (เลข กม./ไมล์ เมื่อกลับถึง)', '{{end_mileage}} กิโลเมตร'],
                ['รวมระยะทางที่ใช้ไปจริงทั้งสิ้น', '{{total_distance}} กิโลเมตร'],
                ['คิดเป็นจำนวนน้ำมันเชื้อเพลิงที่ใช้', '{{fuel_used_liters}} ลิตร'],
            ],
            'colWidths': [95.0, 75.0],
            'font_size': 14.0, 'bold': False, 'align': 'left',
            'text': 'ระยะทางเริ่มต้น {{start_mileage}} กม. | กลับถึง {{end_mileage}} กม. | รวม {{total_distance}} กม. | น้ำมัน {{fuel_used_liters}} ลิตร',
            'default_value': 'ระยะทางเริ่มต้น {{start_mileage}} กม. | กลับถึง {{end_mileage}} กม. | รวม {{total_distance}} กม. | น้ำมัน {{fuel_used_liters}} ลิตร',
        },
        # Signatures at bottom
        {
            'id': 'el_driver_sig',
            'key': 'driver_sig',
            'label': 'ลายมือชื่อพนักงานขับรถ',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 20.0, 'y': 248.0, 'w': 80.0, 'h': 24.0,
            'x_mm': 20.0, 'y_mm': 248.0, 'width_mm': 80.0, 'height_mm': 24.0,
            'text': 'ลงชื่อ...................................................พนักงานขับรถ\n( {{assigned_driver}} )\nวันที่ {{return_date}}',
            'default_value': 'ลงชื่อ...................................................พนักงานขับรถ\n( {{assigned_driver}} )\nวันที่ {{return_date}}',
            'font_size': 14.5, 'bold': False, 'font_bold': False, 'align': 'center',
        },
        {
            'id': 'el_certifier_sig',
            'key': 'certifier_sig',
            'label': 'ลายมือชื่อผู้ใช้รถ / ผู้รับรอง',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 110.0, 'y': 248.0, 'w': 80.0, 'h': 24.0,
            'x_mm': 110.0, 'y_mm': 248.0, 'width_mm': 80.0, 'height_mm': 24.0,
            'text': 'ลงชื่อ...................................................ผู้ใช้รถ / ผู้รับรอง\n( {{requester_name}} )\nวันที่ {{return_date}}',
            'default_value': 'ลงชื่อ...................................................ผู้ใช้รถ / ผู้รับรอง\n( {{requester_name}} )\nวันที่ {{return_date}}',
            'font_size': 14.5, 'bold': False, 'font_bold': False, 'align': 'center',
        },
    ]

    layout_json = {
        'width_mm': 210.0,
        'height_mm': 297.0,
        'orientation': 'portrait',
        'show_print_footer': True,
        'show_page_numbers': True,
        'margins': {'left': 18.0, 'right': 18.0, 'top': 15.0, 'bottom': 15.0},
        'elements_schema': studio_elements,
        'elements': studio_elements,
    }

    form_type, created = FormType.objects.update_or_create(
        code='VEHICLE_REQUEST',
        defaults={
            'name': 'ใบอนุญาตใช้รถส่วนกลาง',
            'category': cat,
            'description': 'แบบฟอร์มขออนุญาตใช้รถส่วนกลางศาลแขวงเชียงดาว ทั้งในเขตและนอกเขตอำนาจศาล พร้อมบันทึกเลขไมล์และน้ำมัน',
            'paper_preset': 'A4',
            'width_mm': 210.0,
            'height_mm': 297.0,
            'orientation': 'portrait',
            'fields_schema': fields_schema,
            'layout_json': layout_json,
            'requires_approval': True,
            'is_vehicle_form': True,
            'sort_order': 1,
            'is_active': True,
        }
    )
    print(f"[{'Created' if created else 'Updated'}] FormType: {form_type.name}")


def seed_field_suggestions():
    suggestions = [
        # Destinations
        ('destination_1', 'ศาลจังหวัดเชียงใหม่', 15),
        ('destination_1', 'สำนักงานอธิบดีผู้พิพากษาภาค ๕', 12),
        ('destination_1', 'ที่ว่าการอำเภอเชียงดาว', 10),
        ('destination_1', 'สถานีตำรวจภูธรเชียงดาว', 8),
        ('destination_1', 'เรือนจำอำเภอฝาง', 6),
        ('destination_1', 'ธนาคารกรุงไทย สาขาเชียงดาว', 14),
        ('destination_1', 'โรงพยาบาลเชียงดาว', 5),
        ('destination_2', 'สำนักงานบังคับคดีจังหวัดเชียงใหม่', 4),
        ('destination_2', 'ศาลอุทธรณ์ภาค ๕', 5),
        # Purposes
        ('purpose_1', 'ส่งสำนวนคดีและเอกสารราชการ', 20),
        ('purpose_1', 'ติดต่อราชการสำนักงานอธิบดีผู้พิพากษาภาค ๕', 14),
        ('purpose_1', 'นำส่งหมายและหมายเรียกพยาน', 12),
        ('purpose_1', 'ร่วมพิธีวางพวงมาลาเนื่องในวันรพี', 5),
        ('purpose_1', 'นำส่งเงินค่าธรรมเนียมศาลและเงินกลางเข้าบัญชีธนาคาร', 16),
        ('purpose_1', 'นำส่งผู้ต้องหา/จำเลย และประสานงานหน่วยงานภายนอก', 7),
        ('purpose_2', 'ประสานงานและตรวจรับพัสดุราชการ', 5),
        # Requester positions
        ('requester_position', 'เจ้าพนักงานศาลยุติธรรมชำนาญการ', 15),
        ('requester_position', 'เจ้าพนักงานศาลยุติธรรมปฏิบัติการ', 12),
        ('requester_position', 'นิติกรปฏิบัติการ', 10),
        ('requester_position', 'เจ้าพนักงานการเงินและบัญชีปฏิบัติงาน', 14),
        ('requester_position', 'เจ้าพนักงานธุรการปฏิบัติงาน', 8),
        ('requester_position', 'พนักงานขับรถยนต์', 6),
        # Approver titles
        ('director_name', 'นางสาวณิชชารีย์ ทรงวุฒิ', 10),
        ('director_position', 'ผู้อำนวยการสำนักอำนวยการประจำศาลแขวงเชียงดาว', 10),
        ('chief_judge_name', 'นายกิตติคุณ ศิริรุ่งโรจน์', 10),
        ('chief_judge_position', 'ผู้พิพากษาหัวหน้าศาลแขวงเชียงดาว', 10),
    ]

    for field_name, value, count in suggestions:
        FieldSuggestion.objects.update_or_create(
            form_code='',
            field_name=field_name,
            value=value,
            defaults={'usage_count': count}
        )
    print(f"Seeded {len(suggestions)} field suggestions for autocomplete.")


def seed_attendance_memo_form():
    cat = FormCategory.objects.get(code='ADMIN')

    fields_schema = [
        {'name': 'requester_name', 'label': 'ข้าพเจ้า (ชื่อ-สกุล)', 'type': 'text', 'required': True, 'order': 1, 'group': 'ข้อมูลผู้เสนอ'},
        {'name': 'requester_position', 'label': 'ตำแหน่ง', 'type': 'text', 'required': True, 'order': 2, 'group': 'ข้อมูลผู้เสนอ'},
        {'name': 'requester_department', 'label': 'กลุ่มงาน / ส่วนงาน', 'type': 'text', 'required': False, 'order': 3, 'group': 'ข้อมูลผู้เสนอ'},
        {'name': 'request_date', 'label': 'วันที่บันทึกข้อความ', 'type': 'date', 'required': True, 'order': 4, 'group': 'ข้อมูลผู้เสนอ'},
        {
            'name': 'reason_type',
            'label': 'เหตุผลกรณีสแกนลายมือชื่อ',
            'type': 'select',
            'options': [
                'ลืมสแกนเวลามาปฏิบัติราชการ',
                'ลืมสแกนเวลากลับจากปฏิบัติราชการ',
                'สแกนเวลาเข้าปฏิบัติราชการแล้วไม่ปรากฏในระบบ',
                'สแกนเวลากลับจากปฏิบัติราชการแล้วไม่ปรากฏในระบบ',
                'มาสแกนฯ ครึ่งวัน',
                'อื่น ๆ',
            ],
            'required': True,
            'default_value': 'ลืมสแกนเวลามาปฏิบัติราชการ',
            'order': 5,
            'group': 'รายละเอียดการลงเวลา',
        },
        {'name': 'incident_date', 'label': 'เมื่อวันที่ (วันที่เกิดเหตุ)', 'type': 'date', 'required': True, 'order': 6, 'group': 'รายละเอียดการลงเวลา'},
        {
            'name': 'half_day_period',
            'label': 'ช่วงเวลา (เฉพาะกรณีมาสแกนฯ ครึ่งวัน)',
            'type': 'select',
            'options': ['-', 'เช้า', 'บ่าย'],
            'required': False,
            'default_value': '-',
            'order': 7,
            'group': 'รายละเอียดการลงเวลา',
        },
        {'name': 'reason_other', 'label': 'รายละเอียดเพิ่มเติม / เหตุผลกรณีอื่น ๆ', 'type': 'multiline', 'required': False, 'order': 8, 'group': 'รายละเอียดการลงเวลา'},
        {'name': 'witness_1_id', 'label': 'พยานคนที่ 1 (รับทราบในระบบ)', 'type': 'user_select', 'required': True, 'order': 9, 'group': 'พยานรับรอง (2 คน)'},
        {'name': 'witness_2_id', 'label': 'พยานคนที่ 2 (รับทราบในระบบ)', 'type': 'user_select', 'required': True, 'order': 10, 'group': 'พยานรับรอง (2 คน)'},
    ]

    # โครงสร้างบันทึกข้อความมาตรฐาน GDMS (ตราครุฑ + หัวเรื่องบันทึกข้อความ + เหตุผล + พยาน 2 คน + คำสั่ง ผอ.)
    studio_elements = [
        {
            'id': 'att_garuda',
            'key': 'garuda',
            'label': 'ตราครุฑ',
            'type': 'image',
            'field_type': 'image',
            'image_source': 'garuda',
            'page': 1,
            'x': 18.0, 'y': 14.0, 'w': 24.0, 'h': 24.0,
            'x_mm': 18.0, 'y_mm': 14.0, 'width_mm': 24.0, 'height_mm': 24.0,
            'text': '', 'default_value': '', 'font_size': 16.0, 'bold': False, 'align': 'center',
        },
        {
            'id': 'att_title',
            'key': 'title',
            'label': 'หัวเรื่อง บันทึกข้อความ',
            'type': 'static_text',
            'field_type': 'static_text',
            'page': 1,
            'x': 75.0, 'y': 20.0, 'w': 80.0, 'h': 12.0,
            'x_mm': 75.0, 'y_mm': 20.0, 'width_mm': 80.0, 'height_mm': 12.0,
            'text': 'บันทึกข้อความ',
            'default_value': 'บันทึกข้อความ',
            'font_size': 29.0, 'bold': True, 'font_bold': True, 'align': 'left',
        },
        {
            'id': 'att_gov_unit',
            'key': 'government_unit',
            'label': 'ส่วนราชการ',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 18.0, 'y': 40.0, 'w': 174.0, 'h': 7.5,
            'x_mm': 18.0, 'y_mm': 40.0, 'width_mm': 174.0, 'height_mm': 7.5,
            'text': '**ส่วนราชการ**   สำนักงานประจำศาลแขวงเชียงดาว',
            'default_value': '**ส่วนราชการ**   สำนักงานประจำศาลแขวงเชียงดาว',
            'font_size': 16.0, 'bold': False, 'align': 'left',
        },
        {
            'id': 'att_memo_no',
            'key': 'memo_no',
            'label': 'ที่',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 18.0, 'y': 47.5, 'w': 95.0, 'h': 7.5,
            'x_mm': 18.0, 'y_mm': 47.5, 'width_mm': 95.0, 'height_mm': 7.5,
            'text': '**ที่**   {{submission_no}}',
            'default_value': '**ที่**   {{submission_no}}',
            'font_size': 16.0, 'bold': False, 'align': 'left',
        },
        {
            'id': 'att_date',
            'key': 'request_date',
            'label': 'วันที่',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 115.0, 'y': 47.5, 'w': 77.0, 'h': 7.5,
            'x_mm': 115.0, 'y_mm': 47.5, 'width_mm': 77.0, 'height_mm': 7.5,
            'text': '**วันที่**   {{request_date}}',
            'default_value': '**วันที่**   {{request_date}}',
            'font_size': 16.0, 'bold': False, 'align': 'left',
        },
        {
            'id': 'att_subject',
            'key': 'subject',
            'label': 'เรื่อง',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 18.0, 'y': 55.0, 'w': 174.0, 'h': 7.5,
            'x_mm': 18.0, 'y_mm': 55.0, 'width_mm': 174.0, 'height_mm': 7.5,
            'text': '**เรื่อง**   ชี้แจงกรณีสแกนลายมือชื่อ',
            'default_value': '**เรื่อง**   ชี้แจงกรณีสแกนลายมือชื่อ',
            'font_size': 16.0, 'bold': False, 'align': 'left',
        },
        {
            'id': 'att_sep_line',
            'key': 'separator_line',
            'label': 'เส้นคั่นหัวกระดาษ',
            'type': 'line',
            'field_type': 'line',
            'page': 1,
            'x': 18.0, 'y': 63.0, 'w': 174.0, 'h': 1.0,
            'x_mm': 18.0, 'y_mm': 63.0, 'width_mm': 174.0, 'height_mm': 1.0,
            'text': '', 'default_value': '', 'font_size': 12.0, 'bold': False, 'align': 'left',
        },
        {
            'id': 'att_to',
            'key': 'to_person',
            'label': 'เรียน',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 18.0, 'y': 66.5, 'w': 174.0, 'h': 7.5,
            'x_mm': 18.0, 'y_mm': 66.5, 'width_mm': 174.0, 'height_mm': 7.5,
            'text': '**เรียน**   ผู้อำนวยการสำนักงานประจำศาลแขวงเชียงดาว',
            'default_value': '**เรียน**   ผู้อำนวยการสำนักงานประจำศาลแขวงเชียงดาว',
            'font_size': 16.0, 'bold': False, 'align': 'left',
        },
        {
            'id': 'att_intro',
            'key': 'intro_paragraph',
            'label': 'เนื้อความนำ',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 18.0, 'y': 75.5, 'w': 174.0, 'h': 16.0,
            'x_mm': 18.0, 'y_mm': 75.5, 'width_mm': 174.0, 'height_mm': 16.0,
            'indent_mm': 22.0, 'first_line_indent_mm': 22.0,
            'text': 'ข้าพเจ้า **{{requester_name}}** ตำแหน่ง {{requester_position}} {{requester_department}} สำนักงานประจำศาลแขวงเชียงดาว ขอเสนอบันทึกข้อความกรณีสแกนลายมือชื่อ เนื่องจาก',
            'default_value': 'ข้าพเจ้า **{{requester_name}}** ตำแหน่ง {{requester_position}} {{requester_department}} สำนักงานประจำศาลแขวงเชียงดาว ขอเสนอบันทึกข้อความกรณีสแกนลายมือชื่อ เนื่องจาก',
            'font_size': 16.0, 'bold': False, 'align': 'left',
        },
        {
            'id': 'att_reasons',
            'key': 'reasons_block',
            'label': 'รายการเหตุผลการสแกนลายมือชื่อ',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 24.0, 'y': 92.5, 'w': 168.0, 'h': 48.0,
            'x_mm': 24.0, 'y_mm': 92.5, 'width_mm': 168.0, 'height_mm': 48.0,
            'text': (
                '{{cb_r1}} ลืมสแกนเวลามาปฏิบัติราชการ   เมื่อวันที่  {{r1_date}}\n'
                '{{cb_r2}} ลืมสแกนเวลากลับจากปฏิบัติราชการ   เมื่อวันที่  {{r2_date}}\n'
                '{{cb_r3}} สแกนเวลาเข้าปฏิบัติราชการแล้วไม่ปรากฏในระบบ   เมื่อวันที่  {{r3_date}}\n'
                '{{cb_r4}} สแกนเวลากลับจากปฏิบัติราชการแล้วไม่ปรากฏในระบบ   เมื่อวันที่  {{r4_date}}\n'
                '{{cb_r5}} มาสแกนฯ ครึ่งวัน   {{cb_morning}} เช้า     {{cb_afternoon}} บ่าย   (วันที่ {{r5_date}})\n'
                '{{cb_r6}} อื่น ๆ  {{reason_other_line}}'
            ),
            'default_value': (
                '{{cb_r1}} ลืมสแกนเวลามาปฏิบัติราชการ   เมื่อวันที่  {{r1_date}}\n'
                '{{cb_r2}} ลืมสแกนเวลากลับจากปฏิบัติราชการ   เมื่อวันที่  {{r2_date}}\n'
                '{{cb_r3}} สแกนเวลาเข้าปฏิบัติราชการแล้วไม่ปรากฏในระบบ   เมื่อวันที่  {{r3_date}}\n'
                '{{cb_r4}} สแกนเวลากลับจากปฏิบัติราชการแล้วไม่ปรากฏในระบบ   เมื่อวันที่  {{r4_date}}\n'
                '{{cb_r5}} มาสแกนฯ ครึ่งวัน   {{cb_morning}} เช้า     {{cb_afternoon}} บ่าย   (วันที่ {{r5_date}})\n'
                '{{cb_r6}} อื่น ๆ  {{reason_other_line}}'
            ),
            'font_size': 15.5, 'bold': False, 'align': 'left', 'line_height': 1.25,
        },
        {
            'id': 'att_closing',
            'key': 'closing_text',
            'label': 'ข้อความลงท้าย',
            'type': 'static_text',
            'field_type': 'static_text',
            'page': 1,
            'x': 18.0, 'y': 142.0, 'w': 174.0, 'h': 8.0,
            'x_mm': 18.0, 'y_mm': 142.0, 'width_mm': 174.0, 'height_mm': 8.0,
            'indent_mm': 22.0, 'first_line_indent_mm': 22.0,
            'text': 'จึงเรียนมาเพื่อโปรดพิจารณาอนุญาต',
            'default_value': 'จึงเรียนมาเพื่อโปรดพิจารณาอนุญาต',
            'font_size': 16.0, 'bold': False, 'align': 'left',
        },
        {
            'id': 'att_req_sig',
            'key': 'requester_sig',
            'label': 'ลงชื่อผู้เสนอ',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 92.0, 'y': 153.0, 'w': 98.0, 'h': 18.0,
            'x_mm': 92.0, 'y_mm': 153.0, 'width_mm': 98.0, 'height_mm': 18.0,
            'text': '.......................................................... ลงชื่อ\n( {{requester_name}} )\n{{requester_position}}',
            'default_value': '.......................................................... ลงชื่อ\n( {{requester_name}} )\n{{requester_position}}',
            'font_size': 15.0, 'bold': False, 'align': 'center',
        },
        {
            'id': 'att_witness_1_sig',
            'key': 'witness_1_sig',
            'label': 'ลงชื่อพยานคนที่ 1',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 92.0, 'y': 176.0, 'w': 98.0, 'h': 18.0,
            'x_mm': 92.0, 'y_mm': 176.0, 'width_mm': 98.0, 'height_mm': 18.0,
            'text': '.......................................................... พยาน\n( {{witness_1_name}} )\n{{witness_1_ack_note}}',
            'default_value': '.......................................................... พยาน\n( {{witness_1_name}} )\n{{witness_1_ack_note}}',
            'font_size': 15.0, 'bold': False, 'align': 'center',
        },
        {
            'id': 'att_witness_2_sig',
            'key': 'witness_2_sig',
            'label': 'ลงชื่อพยานคนที่ 2',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 92.0, 'y': 199.0, 'w': 98.0, 'h': 18.0,
            'x_mm': 92.0, 'y_mm': 199.0, 'width_mm': 98.0, 'height_mm': 18.0,
            'text': '.......................................................... พยาน\n( {{witness_2_name}} )\n{{witness_2_ack_note}}',
            'default_value': '.......................................................... พยาน\n( {{witness_2_name}} )\n{{witness_2_ack_note}}',
            'font_size': 15.0, 'bold': False, 'align': 'center',
        },
        {
            'id': 'att_sep_line_2',
            'key': 'separator_line_2',
            'label': 'เส้นคั่นคำสั่งผู้อำนวยการ',
            'type': 'line',
            'field_type': 'line',
            'page': 1,
            'x': 18.0, 'y': 222.0, 'w': 174.0, 'h': 1.0,
            'x_mm': 18.0, 'y_mm': 222.0, 'width_mm': 174.0, 'height_mm': 1.0,
            'text': '', 'default_value': '', 'font_size': 12.0, 'bold': False, 'align': 'left',
        },
        {
            'id': 'att_dir_order',
            'key': 'director_order',
            'label': 'คำสั่งผู้อำนวยการฯ',
            'type': 'paragraph_template',
            'field_type': 'paragraph_template',
            'page': 1,
            'x': 70.0, 'y': 226.0, 'w': 120.0, 'h': 48.0,
            'x_mm': 70.0, 'y_mm': 226.0, 'width_mm': 120.0, 'height_mm': 48.0,
            'text': '{{director_order_text}}\n\n(ลงชื่อ)..........................................................\n( {{director_name}} )\n{{director_position}}',
            'default_value': '{{director_order_text}}\n\n(ลงชื่อ)..........................................................\n( {{director_name}} )\n{{director_position}}',
            'font_size': 15.0, 'bold': False, 'align': 'center',
        },
    ]

    layout_json = {
        'width_mm': 210.0,
        'height_mm': 297.0,
        'orientation': 'portrait',
        'show_print_footer': True,
        'show_page_numbers': True,
        'margins': {'left': 18.0, 'right': 18.0, 'top': 14.0, 'bottom': 14.0},
        'elements_schema': studio_elements,
        'elements': studio_elements,
    }

    form_type, created = FormType.objects.update_or_create(
        code='ATTENDANCE_MEMO',
        defaults={
            'name': 'บันทึกข้อความชี้แจงกรณีสแกนลายมือชื่อ (ลงเวลาปฏิบัติราชการ)',
            'category': cat,
            'description': 'แบบฟอร์มบันทึกข้อความเสนอผู้อำนวยการฯ กรณีลืมสแกนเวลาเข้า-ออก หรือไม่ปรากฏในระบบ พร้อมพยานรับทราบ 2 คน และแจ้งเตือนผ่าน Court Mailbox',
            'paper_preset': 'A4',
            'width_mm': 210.0,
            'height_mm': 297.0,
            'orientation': 'portrait',
            'fields_schema': fields_schema,
            'layout_json': layout_json,
            'requires_approval': True,
            'requires_witnesses': True,
            'is_vehicle_form': False,
            'sort_order': 2,
            'is_active': True,
        }
    )
    print(f"[{'Created' if created else 'Updated'}] FormType: {form_type.name}")


if __name__ == '__main__':
    print("Starting eForms seed...")
    seed_categories()
    seed_vehicle_types()
    seed_vehicles()
    seed_drivers()
    seed_vehicle_request_form()
    seed_attendance_memo_form()
    seed_field_suggestions()
    print("eForms seed finished successfully!")
