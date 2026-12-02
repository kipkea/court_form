import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import RequestFactory
from eforms.models import FormCategory, FormType, Vehicle, Driver, FormSubmission, FieldSuggestion
from eforms.views import (
    FormCategoryViewSet, FormTypeViewSet, FieldSuggestionViewSet,
    FormSubmissionViewSet, VehicleViewSet
)


def run_tests():
    print("=== Testing eForms Backend APIs ===")
    factory = RequestFactory()

    # 1. Test Categories
    cat_view = FormCategoryViewSet.as_view({'get': 'list'})
    req = factory.get('/api/eforms/categories/')
    resp = cat_view(req)
    assert resp.status_code == 200, f"Categories failed: {resp.status_code}"
    print(f"[PASS] Categories returned {len(resp.data)} items.")

    # 2. Test Form Types
    form_view = FormTypeViewSet.as_view({'get': 'list'})
    req = factory.get('/api/eforms/forms/?category=VEHICLE')
    resp = form_view(req)
    assert resp.status_code == 200, f"Forms failed: {resp.status_code}"
    assert len(resp.data) >= 1, "Expected at least 1 vehicle form"
    form_id = resp.data[0]['id']
    print(f"[PASS] Vehicle FormType found: ID={form_id}, Name='{resp.data[0]['name']}'")

    # 3. Test Field Suggestions
    sugg_view = FieldSuggestionViewSet.as_view({'get': 'list'})
    req = factory.get('/api/eforms/suggestions/?field_name=destination_1')
    resp = sugg_view(req)
    assert resp.status_code == 200, f"Suggestions failed: {resp.status_code}"
    results = resp.data.get('results', [])
    assert len(results) > 0, "Expected suggestions for destination_1"
    print(f"[PASS] Suggestions returned {len(results)} items (e.g. '{results[0]['value']}').")

    # 4. Test Submission Creation (Out-of-jurisdiction)
    sub_create = FormSubmissionViewSet.as_view({'post': 'create'})
    post_payload = {
        'form_type': form_id,
        'requester_name': 'นายทดสอบ ระบบดี',
        'requester_position': 'นิติกรปฏิบัติการ',
        'is_out_of_jurisdiction': True,
        'values': {
            'requester_name': 'นายทดสอบ ระบบดี',
            'requester_position': 'นิติกรปฏิบัติการ',
            'vehicle_type_name': 'รถกระบะ',
            'destination_1': 'ศาลจังหวัดเชียงใหม่',
            'purpose_1': 'ส่งสำนวนคดีและเอกสารราชการสำคัญ',
            'passenger_count': '3',
            'departure_date': '01/12/2569',
            'departure_time': '08:30',
            'return_date': '01/12/2569',
            'return_time': '16:30',
            'request_date': '30/11/2569',
            'is_out_of_jurisdiction': True,
        }
    }
    req = factory.post('/api/eforms/submissions/', post_payload, content_type='application/json')
    resp = sub_create(req)
    assert resp.status_code == 201, f"Submission create failed: {resp.status_code} {resp.data}"
    sub_data = resp.data
    sub_id = sub_data['id']
    sub_no = sub_data['submission_no']
    print(f"[PASS] Submission created: {sub_no} (Status: {sub_data['status']})")
    assert sub_data['status'] == 'PENDING_DIRECTOR', "Initial status should be PENDING_DIRECTOR"

    # 5. Test Dual-Tier Workflow
    action_view = FormSubmissionViewSet.as_view({'post': 'perform_action'})
    vehicle = Vehicle.objects.filter(is_active=True).first()
    driver = Driver.objects.filter(is_active=True).first()

    # Step 5a: Director approves -> because is_out_of_jurisdiction=True, should advance to PENDING_CHIEF
    req = factory.post(f'/api/eforms/submissions/{sub_id}/action/', {
        'action': 'director_approve',
        'comment': 'เห็นควรจัดรถกระบะ 40-0199 ให้ปฏิบัติราชการ',
        'assigned_vehicle': vehicle.id,
        'assigned_driver': driver.id,
        'approver_name': 'นางสาวณิชชารีย์ ทรงวุฒิ',
        'approver_position': 'ผู้อำนวยการฯ',
    }, content_type='application/json')
    resp = action_view(req, pk=sub_id)
    assert resp.status_code == 200, f"Director action failed: {resp.data}"
    assert resp.data['status'] == 'PENDING_CHIEF', f"Expected PENDING_CHIEF, got {resp.data['status']}"
    print(f"[PASS] Director approved. Workflow moved to: {resp.data['status']}")

    # Step 5b: Chief Judge approves -> should advance to APPROVED
    req = factory.post(f'/api/eforms/submissions/{sub_id}/action/', {
        'action': 'chief_approve',
        'comment': 'อนุญาต',
        'approver_name': 'นายกิตติคุณ ศิริรุ่งโรจน์',
        'approver_position': 'ผู้พิพากษาหัวหน้าศาลแขวงเชียงดาว',
    }, content_type='application/json')
    resp = action_view(req, pk=sub_id)
    assert resp.status_code == 200, f"Chief Judge action failed: {resp.data}"
    assert resp.data['status'] == 'APPROVED', f"Expected APPROVED, got {resp.data['status']}"
    print(f"[PASS] Chief Judge approved. Workflow moved to: {resp.data['status']}")

    # 6. Test PDF Rendering
    render_view = FormSubmissionViewSet.as_view({'get': 'render_pdf'})
    req = factory.get(f'/api/eforms/submissions/{sub_id}/render-pdf/')
    resp = render_view(req, pk=sub_id)
    assert resp.status_code == 200, f"PDF Render failed: {resp.status_code}"
    assert resp.content.startswith(b'%PDF'), "Rendered content is not valid PDF"
    print(f"[PASS] Rendered PDF size: {len(resp.content):,} bytes (PDF valid header %PDF-1.4)")

    # 7. Test Complete Trip (Record Mileage & Fuel)
    complete_view = FormSubmissionViewSet.as_view({'post': 'complete_trip'})
    init_mileage = vehicle.current_mileage
    new_mileage = init_mileage + 158.0
    req = factory.post(f'/api/eforms/submissions/{sub_id}/complete-trip/', {
        'start_mileage': init_mileage,
        'end_mileage': new_mileage,
        'fuel_liters': 25.5,
        'fuel_amount': 780.0,
        'receipt_number': 'PTT-69001',
        'station_name': 'ปตท. เชียงดาว',
        'certified_by_driver': True,
        'certified_by_requester': True,
        'notes': 'เดินทางไป-กลับศาลจังหวัดเชียงใหม่ เรียบร้อยดี',
    }, content_type='application/json')
    resp = complete_view(req, pk=sub_id)
    assert resp.status_code == 200, f"Complete trip failed: {resp.data}"
    assert resp.data['status'] == 'COMPLETED', f"Expected COMPLETED, got {resp.data['status']}"
    vehicle.refresh_from_db()
    assert vehicle.current_mileage == new_mileage, f"Vehicle mileage not updated: {vehicle.current_mileage} != {new_mileage}"
    print(f"[PASS] Trip completed! Vehicle mileage updated from {init_mileage} to {vehicle.current_mileage} km (+158 km).")

    print("\nALL EFORMS BACKEND TESTS PASSED SUCCESSFULLY!")


if __name__ == '__main__':
    run_tests()
