import 'dart:convert';
import 'dart:typed_data';
import 'package:court_shared_ui/court_shared_ui.dart';
import 'api_service.dart';
import 'web_helper.dart';

/// Adapter connecting Court eForms backend (`/api/eforms/forms/`)
/// to the shared [CourtDocumentStudioDialog] in `court_shared_ui`.
class EFormsStudioAdapter extends DocumentStudioAdapter {
  final ApiService api;
  final bool isUserAdmin;
  final String userName;

  List<Map<String, dynamic>> _templates = [];
  Map<String, dynamic> _fieldDictionary = {};
  Map<String, dynamic> _liveContext = {};
  final String _garudaBase64 = '';
  String? _errorMessage;

  EFormsStudioAdapter({
    required this.api,
    this.isUserAdmin = true,
    this.userName = 'เจ้าหน้าที่ศาลแขวงเชียงดาว',
  });

  @override
  bool get isAdmin => isUserAdmin;

  @override
  String get currentUserName => userName;

  @override
  String? get errorMessage => _errorMessage;

  @override
  List<Map<String, dynamic>> get templates => _templates;

  @override
  Map<String, dynamic> get fieldDictionary => _fieldDictionary;

  @override
  Map<String, dynamic> get liveContext => _liveContext;

  @override
  String get garudaBase64 => _garudaBase64;

  @override
  String get studioTitle => 'สตูดิโอออกแบบแม่แบบพิมพ์แบบฟอร์มศาล (Court eForms Studio)';

  @override
  List<MapEntry<String, String>> get templateCategories => const [
        MapEntry('VEHICLE', 'งานยานพาหนะ / ยานพาหนะส่วนกลาง'),
        MapEntry('FINANCE', 'งานการเงินและบัญชี'),
        MapEntry('WELFARE', 'สวัสดิการบุคลากร'),
        MapEntry('ADMIN', 'งานธุรการและสารบรรณ'),
        MapEntry('GENERAL', 'งานบริการส่วนรวม / อื่นๆ'),
      ];

  @override
  String get defaultNewCategory => 'VEHICLE';

  @override
  Future<void> loadInit() async {
    _errorMessage = null;
    try {
      final list = await api.fetchEformTypes();
      _templates = [];
      for (final item in list) {
        final id = item['id'] as int;
        // Fetch detailed template with layout_json
        final detail = await api.fetchEformTypeDetail(id);
        final layout = detail['layout_json'] as Map? ?? {};
        _templates.add({
          'id': id,
          'code': detail['code'] ?? '',
          'name': detail['name'] ?? '',
          'category': detail['category_code'] ?? 'GENERAL',
          'description': detail['description'] ?? '',
          'width_mm': (detail['width_mm'] ?? 210.0).toDouble(),
          'height_mm': (detail['height_mm'] ?? 297.0).toDouble(),
          'orientation': detail['orientation'] ?? 'portrait',
          'elements_schema': layout['elements_schema'] ?? layout['elements'] ?? [],
          'margins': layout['margins'] ?? {'left': 18.0, 'right': 18.0, 'top': 15.0, 'bottom': 15.0},
        });
      }

      // Pre-fill Thai Court standard field dictionary
      _fieldDictionary = {
        'ผู้ขออนุญาต': {
          'requester_name': 'ชื่อ-สกุล ผู้ขออนุญาต',
          'requester_position': 'ตำแหน่ง ผู้ขออนุญาต',
          'requester_department': 'กลุ่มงาน/ส่วนงาน',
          'submission_no': 'เลขที่คำขอ (เช่น EF-2569-0001)',
          'request_date': 'วันที่ยื่นคำขอ (วว/ดด/ปปปป)',
        },
        'ยานพาหนะและการเดินทาง': {
          'vehicle_type_name': 'ประเภทรถที่ขอ',
          'cb_van': 'เครื่องหมายกาถูกรถตู้ [ / ] หรือ [   ]',
          'cb_pickup': 'เครื่องหมายกาถูกรถกระบะ [ / ] หรือ [   ]',
          'cb_sedan': 'เครื่องหมายกาถูกรถเก๋ง [ / ] หรือ [   ]',
          'cb_truck': 'เครื่องหมายกาถูกรถบรรทุก ๖ ล้อ [ / ] หรือ [   ]',
          'cb_moto': 'เครื่องหมายกาถูกรถจักรยานยนต์ [ / ] หรือ [   ]',
          'destination_1': 'สถานที่ปฏิบัติราชการ (๑)',
          'purpose_1': 'วัตถุประสงค์ (๑)',
          'destination_2': 'สถานที่ปฏิบัติราชการ (๒)',
          'purpose_2': 'วัตถุประสงค์ (๒)',
          'destination_3': 'สถานที่ปฏิบัติราชการ (๓)',
          'purpose_3': 'วัตถุประสงค์ (๓)',
          'passenger_count': 'จำนวนคนนั่ง (คน)',
          'departure_date': 'วันที่ออกเดินทาง',
          'departure_time': 'เวลาออกเดินทาง',
          'return_date': 'ถึงวันที่กลับ',
          'return_time': 'เวลากลับถึง',
        },
        'การจัดรถและคำสั่ง': {
          'assigned_plate': 'หมายเลขทะเบียนรถที่จัดให้',
          'assigned_driver': 'พนักงานขับรถที่มอบหมาย',
          'director_name': 'ชื่อ ผอ. / ผู้มีอำนาจสั่งการ',
          'director_position': 'ตำแหน่ง ผอ.',
          'chief_judge_name': 'ชื่อผู้พิพากษาหัวหน้าศาล',
          'chief_judge_position': 'ตำแหน่งหัวหน้าศาล',
          'approval_decision': 'คำสั่ง (อนุญาต / ไม่อนุมัติ)',
        },
        'บันทึกระยะทางและน้ำมัน': {
          'start_mileage': 'เลขระยะทางก่อนออกเดินทาง (กม.)',
          'end_mileage': 'เลขระยะทางเมื่อกลับถึง (กม.)',
          'total_distance': 'ระยะทางรวม (กม.)',
          'fuel_used_liters': 'ใช้น้ำมันเชื้อเพลิงไปจำนวน (ลิตร)',
        },
      };

      // Live context for previewing on canvas
      _liveContext = {
        'submission_no': 'EF-2569-0001',
        'requester_name': 'นายทดสอบ ประจำศาล',
        'requester_position': 'เจ้าพนักงานศาลยุติธรรมชำนาญการ',
        'requester_department': 'กลุ่มงานบริการประชาชนและประชาสัมพันธ์',
        'request_date': '๓๐ พฤศจิกายน ๒๕๖๙',
        'vehicle_type_name': 'รถกระบะ',
        'cb_van': '[   ]',
        'cb_pickup': '[ / ]',
        'cb_sedan': '[   ]',
        'cb_truck': '[   ]',
        'cb_moto': '[   ]',
        'destination_1': 'ศาลจังหวัดเชียงใหม่',
        'purpose_1': 'ส่งสำนวนคดีและเอกสารราชการสำคัญ',
        'destination_2': '',
        'purpose_2': '',
        'destination_3': '',
        'purpose_3': '',
        'passenger_count': '๓',
        'departure_date': '๑ ธันวาคม ๒๕๖๙',
        'departure_time': '๐๘:๓๐',
        'return_date': '๑ ธันวาคม ๒๕๖๙',
        'return_time': '๑๖:๓๐',
        'assigned_plate': '๔๐-๐๑๙๙ เชียงใหม่',
        'assigned_driver': 'นายชาญชัย มุ่งมั่น',
        'director_name': 'นางสาวณิชชารีย์ ทรงวุฒิ',
        'director_position': 'ผู้อำนวยการสำนักอำนวยการประจำศาลแขวงเชียงดาว',
        'chief_judge_name': 'นายกิตติคุณ ศิริรุ่งโรจน์',
        'chief_judge_position': 'ผู้พิพากษาหัวหน้าศาลแขวงเชียงดาว',
        'approval_decision': 'อนุญาต',
        'start_mileage': '๘๕,๒๔๐',
        'end_mileage': '๘๕,๓๙๘',
        'total_distance': '๑๕๘',
        'fuel_used_liters': '๒๕.๕',
      };
    } catch (e) {
      _errorMessage = e.toString();
    }
  }

  @override
  Future<Map<String, dynamic>?> saveTemplate(int id, Map<String, dynamic> payload) async {
    _errorMessage = null;
    try {
      final elems = payload['elements_schema'] ?? [];
      final layoutJson = {
        'width_mm': payload['width_mm'] ?? 210.0,
        'height_mm': payload['height_mm'] ?? 297.0,
        'orientation': payload['orientation'] ?? 'portrait',
        'show_print_footer': payload['show_print_footer'] ?? true,
        'show_page_numbers': payload['show_page_numbers'] ?? true,
        'margins': payload['margins'] ?? {},
        'elements_schema': elems,
        'elements': elems,
      };
      final updateData = {
        'name': payload['name'],
        'width_mm': payload['width_mm'],
        'height_mm': payload['height_mm'],
        'orientation': payload['orientation'],
        'layout_json': layoutJson,
      };
      final updated = await api.updateEformType(id, updateData);
      final idx = _templates.indexWhere((t) => t['id'] == id);
      final updatedTpl = {
        'id': id,
        'code': updated['code'] ?? '',
        'name': updated['name'] ?? '',
        'category': updated['category_code'] ?? 'GENERAL',
        'description': updated['description'] ?? '',
        'width_mm': (updated['width_mm'] ?? 210.0).toDouble(),
        'height_mm': (updated['height_mm'] ?? 297.0).toDouble(),
        'orientation': updated['orientation'] ?? 'portrait',
        'elements_schema': layoutJson['elements'],
        'margins': layoutJson['margins'],
      };
      if (idx >= 0) {
        _templates[idx] = updatedTpl;
      } else {
        _templates.add(updatedTpl);
      }
      return updatedTpl;
    } catch (e) {
      _errorMessage = e.toString();
      return null;
    }
  }

  @override
  Future<Map<String, dynamic>?> createTemplate(Map<String, dynamic> payload) async {
    _errorMessage = null;
    try {
      final code = (payload['code'] ?? 'FORM_${DateTime.now().millisecondsSinceEpoch}').toString();
      final elems = payload['elements_schema'] ?? [];
      final layoutJson = {
        'width_mm': payload['width_mm'] ?? 210.0,
        'height_mm': payload['height_mm'] ?? 297.0,
        'orientation': payload['orientation'] ?? 'portrait',
        'show_print_footer': payload['show_print_footer'] ?? true,
        'show_page_numbers': payload['show_page_numbers'] ?? true,
        'margins': payload['margins'] ?? {},
        'elements_schema': elems,
        'elements': elems,
      };
      final createData = {
        'code': code,
        'name': payload['name'] ?? 'แบบฟอร์มใหม่',
        'width_mm': payload['width_mm'] ?? 210.0,
        'height_mm': payload['height_mm'] ?? 297.0,
        'orientation': payload['orientation'] ?? 'portrait',
        'layout_json': layoutJson,
      };
      final created = await api.createEformType(createData);
      final createdTpl = {
        'id': created['id'],
        'code': created['code'],
        'name': created['name'],
        'category': created['category_code'] ?? 'GENERAL',
        'description': created['description'] ?? '',
        'width_mm': (created['width_mm'] ?? 210.0).toDouble(),
        'height_mm': (created['height_mm'] ?? 297.0).toDouble(),
        'orientation': created['orientation'] ?? 'portrait',
        'elements_schema': layoutJson['elements'],
        'margins': layoutJson['margins'],
      };
      _templates.add(createdTpl);
      return createdTpl;
    } catch (e) {
      _errorMessage = e.toString();
      return null;
    }
  }

  @override
  Future<Map<String, dynamic>?> resetTemplateDefault(int id) async {
    await loadInit();
    return _templates.where((t) => t['id'] == id).firstOrNull;
  }

  @override
  Future<Map<String, dynamic>?> importTemplateFile({
    required List<int> bytes,
    required String filename,
  }) async {
    _errorMessage = null;
    try {
      final content = utf8.decode(bytes);
      final jsonMap = json.decode(content) as Map<String, dynamic>;
      final code = jsonMap['code'] ?? 'IMPORT_${DateTime.now().millisecondsSinceEpoch}';
      final createData = {
        'code': code,
        'name': jsonMap['name'] ?? filename,
        'width_mm': jsonMap['width_mm'] ?? 210.0,
        'height_mm': jsonMap['height_mm'] ?? 297.0,
        'orientation': jsonMap['orientation'] ?? 'portrait',
        'layout_json': {
          'width_mm': jsonMap['width_mm'] ?? 210.0,
          'height_mm': jsonMap['height_mm'] ?? 297.0,
          'elements': jsonMap['elements_schema'] ?? [],
          'margins': jsonMap['margins'] ?? {},
        },
      };
      final res = await api.createEformType(createData);
      await loadInit();
      return res;
    } catch (e) {
      _errorMessage = e.toString();
      rethrow;
    }
  }

  @override
  String? getPdfPreviewUrl(int templateId, {double offsetX = 0.0, double offsetY = 0.0}) {
    // Handled via onOpenUrl
    return 'eforms-preview://$templateId?ox=$offsetX&oy=$offsetY';
  }

  @override
  String? getTemplateExportUrl(int templateId) {
    return 'eforms-export://$templateId';
  }

  @override
  String? getTemplatesExportAllUrl() {
    return 'eforms-export-all://all';
  }

  @override
  Future<void> Function(String url)? get onOpenUrl => (String url) async {
        if (url.startsWith('eforms-preview://')) {
          final uri = Uri.parse(url);
          final id = int.tryParse(uri.host) ?? 0;
          final ox = double.tryParse(uri.queryParameters['ox'] ?? '0') ?? 0.0;
          final oy = double.tryParse(uri.queryParameters['oy'] ?? '0') ?? 0.0;
          final tpl = _templates.where((t) => t['id'] == id).firstOrNull;
          if (tpl != null) {
            final layoutJson = {
              'name': tpl['name'] ?? 'Preview',
              'width_mm': tpl['width_mm'] ?? 210.0,
              'height_mm': tpl['height_mm'] ?? 297.0,
              'orientation': tpl['orientation'] ?? 'portrait',
              'default_offset_x_mm': ox,
              'default_offset_y_mm': oy,
              'show_print_footer': true,
              'elements_schema': tpl['elements_schema'] ?? [],
            };
            final bytes = await api.fetchStudioPreviewPdfBytes(layoutJson, _liveContext);
            if (bytes.isNotEmpty) {
              await printPdfBytes(bytes, filename: '${tpl['code'] ?? 'preview'}.pdf');
            }
          }
        } else if (url.startsWith('eforms-export://')) {
          final uri = Uri.parse(url);
          final id = int.tryParse(uri.host) ?? 0;
          final tpl = _templates.where((t) => t['id'] == id).firstOrNull;
          if (tpl != null) {
            final jsonStr = const JsonEncoder.withIndent('  ').convert(tpl);
            await saveFileBytes(
              Uint8List.fromList(utf8.encode(jsonStr)),
              '${tpl['code'] ?? id}_template.json',
              mimeType: 'application/json',
            );
          }
        } else if (url.startsWith('eforms-export-all://')) {
          final jsonStr = const JsonEncoder.withIndent('  ').convert(_templates);
          await saveFileBytes(
            Uint8List.fromList(utf8.encode(jsonStr)),
            'eforms_all_templates.json',
            mimeType: 'application/json',
          );
        }
      };
}
