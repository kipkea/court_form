import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';

class ApiService {
  late final Dio _dio;
  String? _token;

  ApiService() {
    String baseUrl = '/api/form/';
    if (kIsWeb) {
      final origin = Uri.base.origin;
      final port = Uri.base.port;
      if (port != 8007 && port != 80 && port != 443 && origin.contains('localhost')) {
        baseUrl = 'http://localhost:8007/api/form/';
      } else {
        baseUrl = '$origin/api/form/';
      }
    } else {
      baseUrl = 'http://localhost:8007/api/form/';
    }

    _dio = Dio(BaseOptions(
      baseUrl: baseUrl,
      connectTimeout: const Duration(seconds: 20),
      receiveTimeout: const Duration(seconds: 60),
    ));

    _dio.interceptors.add(InterceptorsWrapper(
      onRequest: (options, handler) {
        if (_token != null && _token!.isNotEmpty) {
          options.headers['Authorization'] = 'Bearer $_token';
        }
        return handler.next(options);
      },
    ));
  }

  void setToken(String? token) {
    _token = token;
  }

  String? get token => _token;

  Future<Map<String, dynamic>> verifySsoTicket(String ticket) async {
    final res = await _dio.post('auth/sso-verify/', data: {'sso_ticket': ticket});
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> loginDirect(String username, String password) async {
    final res = await _dio.post('auth/login/', data: {
      'username': username,
      'password': password,
    });
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> fetchCurrentUser() async {
    final res = await _dio.get('auth/me/');
    return Map<String, dynamic>.from(res.data);
  }

  Future<List<Map<String, dynamic>>> fetchPaperSizes() async {
    final res = await _dio.get('paper-sizes/');
    return List<Map<String, dynamic>>.from(res.data);
  }

  Future<List<Map<String, dynamic>>> fetchTemplates({String? category}) async {
    final res = await _dio.get('templates/', queryParameters: {
      if (category != null && category != 'ALL') 'category': category,
    });
    return List<Map<String, dynamic>>.from(res.data);
  }

  Future<Map<String, dynamic>> createTemplate(Map<String, dynamic> data) async {
    final res = await _dio.post('templates/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> updateTemplate(int id, Map<String, dynamic> data) async {
    final res = await _dio.put('templates/$id/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> duplicateTemplate(int id, {String? name}) async {
    final res = await _dio.post('templates/$id/duplicate/', data: {
      'name': ?name,
    });
    return Map<String, dynamic>.from(res.data);
  }

  Future<void> deleteTemplate(int id) async {
    await _dio.delete('templates/$id/');
  }

  Future<List<Map<String, dynamic>>> fetchDataSources() async {
    final res = await _dio.get('data-sources/');
    return List<Map<String, dynamic>>.from(res.data);
  }

  Future<Map<String, dynamic>> updateDataSource(int id, Map<String, dynamic> data) async {
    final res = await _dio.patch('data-sources/$id/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> fetchDataSourceRecords(String sourceCode, {String search = ''}) async {
    final res = await _dio.get(
      'data-sources/$sourceCode/records/',
      queryParameters: {'search': search},
    );
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> parseBatchFile(Uint8List bytes, String filename) async {
    final formData = FormData.fromMap({
      'file': MultipartFile.fromBytes(bytes, filename: filename),
    });
    final res = await _dio.post('batch/parse-file/', data: formData);
    return Map<String, dynamic>.from(res.data);
  }

  Future<List<Map<String, dynamic>>> fetchPrinterProfiles() async {
    final res = await _dio.get('printer-profiles/');
    return List<Map<String, dynamic>>.from(res.data);
  }

  Future<Map<String, dynamic>> createPrinterProfile(Map<String, dynamic> data) async {
    final res = await _dio.post('printer-profiles/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<void> deletePrinterProfile(int id) async {
    await _dio.delete('printer-profiles/$id/');
  }

  Future<Map<String, dynamic>> renderForm(Map<String, dynamic> payload) async {
    final res = await _dio.post('render/', data: payload);
    return Map<String, dynamic>.from(res.data);
  }

  Future<List<Map<String, dynamic>>> fetchPrintLogs({
    String search = '',
    String actionType = 'ALL',
    int? templateId,
  }) async {
    final res = await _dio.get('print-logs/', queryParameters: {
      if (search.isNotEmpty) 'search': search,
      if (actionType.isNotEmpty && actionType != 'ALL') 'action_type': actionType,
      if (templateId != null) 'template_id': templateId.toString(),
    });
    return List<Map<String, dynamic>>.from(res.data);
  }

  Future<Map<String, dynamic>> fetchPrintLogSummary() async {
    final res = await _dio.get('print-logs/summary/');
    return Map<String, dynamic>.from(res.data);
  }

  // ===========================================================================
  // eForms & Vehicle Management APIs
  // ===========================================================================

  Future<List<Map<String, dynamic>>> fetchEformCategories({bool activeOnly = false}) async {
    final res = await _dio.get('../eforms/categories/', queryParameters: {
      if (activeOnly) 'active_only': 'true',
    });
    return List<Map<String, dynamic>>.from(res.data);
  }

  Future<Map<String, dynamic>> createEformCategory(Map<String, dynamic> data) async {
    final res = await _dio.post('../eforms/categories/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> updateEformCategory(int id, Map<String, dynamic> data) async {
    final res = await _dio.put('../eforms/categories/$id/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<void> deleteEformCategory(int id) async {
    await _dio.delete('../eforms/categories/$id/');
  }

  Future<List<Map<String, dynamic>>> fetchEformTypes({
    String? category,
    bool? isVehicle,
    bool activeOnly = false,
  }) async {
    final res = await _dio.get('../eforms/forms/', queryParameters: {
      if (category != null && category != 'ALL') 'category': category,
      if (isVehicle != null) 'is_vehicle_form': isVehicle.toString(),
      if (activeOnly) 'active_only': 'true',
    });
    return List<Map<String, dynamic>>.from(res.data);
  }

  Future<Map<String, dynamic>> fetchEformTypeDetail(int id) async {
    final res = await _dio.get('../eforms/forms/$id/');
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> createEformType(Map<String, dynamic> data) async {
    final res = await _dio.post('../eforms/forms/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> updateEformType(int id, Map<String, dynamic> data) async {
    final res = await _dio.patch('../eforms/forms/$id/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> duplicateEformType(int id) async {
    final res = await _dio.post('../eforms/forms/$id/duplicate/');
    return Map<String, dynamic>.from(res.data);
  }

  Future<void> deleteEformType(int id) async {
    await _dio.delete('../eforms/forms/$id/');
  }

  Future<List<Map<String, dynamic>>> fetchEformUsers({String? q}) async {
    final res = await _dio.get('../eforms/users/', queryParameters: {
      if (q != null && q.isNotEmpty) 'q': q,
    });
    final list = res.data['results'] as List? ?? [];
    return List<Map<String, dynamic>>.from(list);
  }

  Future<List<Map<String, dynamic>>> fetchSuggestions(
    String fieldName, {
    String? formCode,
    String? q,
  }) async {
    final res = await _dio.get('../eforms/suggestions/', queryParameters: {
      'field_name': fieldName,
      if (formCode != null && formCode.isNotEmpty) 'form_code': formCode,
      if (q != null && q.isNotEmpty) 'q': q,
    });
    final list = res.data['results'] as List? ?? [];
    return List<Map<String, dynamic>>.from(list);
  }

  Future<void> recordSuggestion(String fieldName, String value, {String? formCode}) async {
    await _dio.post('../eforms/suggestions/', data: {
      'field_name': fieldName,
      'value': value,
      'form_code': ?formCode,
    });
  }

  Future<List<Map<String, dynamic>>> fetchVehicles({
    String? status,
    String? type,
    bool activeOnly = false,
  }) async {
    final res = await _dio.get('../eforms/vehicles/', queryParameters: {
      if (status != null && status != 'ALL') 'status': status,
      if (type != null && type != 'ALL') 'type': type,
      if (activeOnly) 'active_only': 'true',
    });
    return List<Map<String, dynamic>>.from(res.data);
  }

  Future<Map<String, dynamic>> createVehicle(Map<String, dynamic> data) async {
    final res = await _dio.post('../eforms/vehicles/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> updateVehicle(int id, Map<String, dynamic> data) async {
    final res = await _dio.put('../eforms/vehicles/$id/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<void> deleteVehicle(int id) async {
    await _dio.delete('../eforms/vehicles/$id/');
  }

  Future<List<Map<String, dynamic>>> fetchVehicleTypes() async {
    final res = await _dio.get('../eforms/vehicle-types/');
    return List<Map<String, dynamic>>.from(res.data);
  }

  Future<List<Map<String, dynamic>>> fetchDrivers({bool activeOnly = false}) async {
    final res = await _dio.get('../eforms/drivers/', queryParameters: {
      if (activeOnly) 'active_only': 'true',
    });
    return List<Map<String, dynamic>>.from(res.data);
  }

  Future<Map<String, dynamic>> createDriver(Map<String, dynamic> data) async {
    final res = await _dio.post('../eforms/drivers/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<List<Map<String, dynamic>>> fetchSubmissions({
    String? status,
    String? formCode,
    String? q,
    bool? myOnly,
  }) async {
    final res = await _dio.get('../eforms/submissions/', queryParameters: {
      if (status != null && status != 'ALL') 'status': status,
      if (formCode != null && formCode.isNotEmpty) 'form_code': formCode,
      if (q != null && q.isNotEmpty) 'q': q,
      if (myOnly == true) 'my_only': 'true',
    });
    return List<Map<String, dynamic>>.from(res.data);
  }

  Future<Map<String, dynamic>> fetchSubmissionDetail(int id) async {
    final res = await _dio.get('../eforms/submissions/$id/');
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> createSubmission(Map<String, dynamic> data) async {
    final res = await _dio.post('../eforms/submissions/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> performSubmissionAction(int id, Map<String, dynamic> data) async {
    final res = await _dio.post('../eforms/submissions/$id/action/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<Map<String, dynamic>> completeSubmissionTrip(int id, Map<String, dynamic> data) async {
    final res = await _dio.post('../eforms/submissions/$id/complete-trip/', data: data);
    return Map<String, dynamic>.from(res.data);
  }

  Future<Uint8List> fetchSubmissionPdfBytes(int id) async {
    final res = await _dio.get<List<int>>(
      '../eforms/submissions/$id/render-pdf/',
      options: Options(responseType: ResponseType.bytes),
    );
    return Uint8List.fromList(res.data ?? []);
  }

  Future<Uint8List> fetchStudioPreviewPdfBytes(
    Map<String, dynamic> layoutJson,
    Map<String, dynamic> values,
  ) async {
    final res = await _dio.post<List<int>>(
      '../eforms/render-studio-pdf/',
      data: {
        'layout_json': layoutJson,
        'values': values,
      },
      options: Options(responseType: ResponseType.bytes),
    );
    return Uint8List.fromList(res.data ?? []);
  }

  String getSubmissionPdfUrl(int id) {
    final origin = _dio.options.baseUrl;
    final cleanOrigin = origin.endsWith('/') ? origin.substring(0, origin.length - 1) : origin;
    final parent = cleanOrigin.replaceAll('/api/form', '/api/eforms');
    final tokParam = _token != null && _token!.isNotEmpty ? '?token=$_token' : '';
    return '$parent/submissions/$id/render-pdf/$tokParam';
  }
}
