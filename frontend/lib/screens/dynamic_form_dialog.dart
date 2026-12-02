import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';
import '../providers/form_provider.dart';
import '../services/api_service.dart';
import '../services/web_helper.dart';

class DynamicFormDialog extends StatefulWidget {
  final ApiService api;
  final Map<String, dynamic> formType;
  final VoidCallback? onSubmitted;

  const DynamicFormDialog({
    super.key,
    required this.api,
    required this.formType,
    this.onSubmitted,
  });

  @override
  State<DynamicFormDialog> createState() => _DynamicFormDialogState();
}

class _DynamicFormDialogState extends State<DynamicFormDialog> {
  final _formKey = GlobalKey<FormState>();
  final Map<String, dynamic> _values = {};
  final Map<String, TextEditingController> _controllers = {};
  List<Map<String, dynamic>> _users = [];
  bool _isLoadingUsers = false;
  bool _isSubmitting = false;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _initFields();
    _maybeLoadUsers();
  }

  Future<void> _maybeLoadUsers() async {
    final fields = widget.formType['fields_schema'] as List? ?? [];
    final hasUserSelect = fields.any((raw) => ((raw as Map)['type'] ?? '').toString().toLowerCase() == 'user_select');
    if (!hasUserSelect) return;
    setState(() => _isLoadingUsers = true);
    try {
      final list = await widget.api.fetchEformUsers();
      if (mounted) {
        setState(() {
          _users = list;
          _isLoadingUsers = false;
        });
      }
    } catch (_) {
      if (mounted) setState(() => _isLoadingUsers = false);
    }
  }

  void _initFields() {
    final fields = widget.formType['fields_schema'] as List? ?? [];
    final now = DateTime.now();
    final thaiDateStr = '${now.day.toString().padLeft(2, '0')}/${now.month.toString().padLeft(2, '0')}/${now.year + 543}';
    final tf = DateFormat('HH:mm');

    String autoName = '';
    String autoPos = '';
    String autoDept = '';
    try {
      final prov = Provider.of<FormProvider>(context, listen: false);
      if (prov.user != null) {
        autoName = prov.displayName;
        autoPos = prov.position;
        autoDept = prov.department;
      }
    } catch (_) {}

    for (final raw in fields) {
      final f = Map<String, dynamic>.from(raw as Map);
      final name = f['name'] as String;
      final type = (f['type'] ?? 'text').toString().toLowerCase();
      final defaultVal = (f['default_value'] ?? '').toString();

      if (type == 'checkbox') {
        _values[name] = f['default_value'] == true || defaultVal == 'true';
      } else if (type == 'date') {
        final val = defaultVal.isNotEmpty ? defaultVal : thaiDateStr;
        _values[name] = val;
        _controllers[name] = TextEditingController(text: val);
      } else if (type == 'time') {
        final val = defaultVal.isNotEmpty ? defaultVal : tf.format(now);
        _values[name] = val;
        _controllers[name] = TextEditingController(text: val);
      } else if (type == 'user_select') {
        _values[name] = defaultVal;
      } else {
        String initVal = defaultVal;
        if (initVal.isEmpty && name == 'requester_name') initVal = autoName;
        if (initVal.isEmpty && name == 'requester_position') initVal = autoPos;
        if (initVal.isEmpty && name == 'requester_department') initVal = autoDept;
        _values[name] = initVal;
        _controllers[name] = TextEditingController(text: initVal);
      }
    }
  }

  @override
  void dispose() {
    for (final c in _controllers.values) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _submitForm() async {
    if (!_formKey.currentState!.validate()) return;
    _formKey.currentState!.save();

    setState(() {
      _isSubmitting = true;
      _errorMessage = null;
    });

    try {
      final payload = {
        'form_type': widget.formType['id'],
        'values': _values,
        'submit_now': true,
      };

      final res = await widget.api.createSubmission(payload);
      final subId = res['id'] as int;
      final subNo = res['submission_no'] as String;

      if (!mounted) return;
      setState(() => _isSubmitting = false);

      widget.onSubmitted?.call();

      // Show success modal with PDF printing
      await showDialog(
        context: context,
        builder: (ctx) => AlertDialog(
          icon: const Icon(Icons.check_circle_rounded, color: Colors.teal, size: 54),
          title: Text(
            'ยื่นคำขอเรียบร้อยแล้ว',
            style: GoogleFonts.sarabun(fontWeight: FontWeight.bold),
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'เลขที่คำขอ: $subNo',
                style: GoogleFonts.sarabun(fontSize: 16, fontWeight: FontWeight.bold, color: Colors.teal.shade800),
              ),
              const SizedBox(height: 8),
              Text(
                'ระบบได้บันทึกข้อมูลและส่งเรื่องเข้ากระบวนการพิจารณาเรียบร้อยแล้ว ท่านสามารถพิมพ์ใบคำขอเพื่อเป็นหลักฐานได้ทันที',
                style: GoogleFonts.sarabun(fontSize: 14),
              ),
            ],
          ),
          actions: [
            OutlinedButton.icon(
              onPressed: () => Navigator.pop(ctx),
              icon: const Icon(Icons.close),
              label: Text('ปิดหน้าต่าง', style: GoogleFonts.sarabun()),
            ),
            ElevatedButton.icon(
              style: ElevatedButton.styleFrom(
                backgroundColor: const Color(0xFF00695C),
                foregroundColor: Colors.white,
              ),
              onPressed: () async {
                try {
                  final bytes = await widget.api.fetchSubmissionPdfBytes(subId);
                  if (bytes.isNotEmpty) {
                    await printPdfBytes(bytes, filename: '$subNo.pdf');
                  }
                } catch (e) {
                  if (ctx.mounted) {
                    ScaffoldMessenger.of(ctx).showSnackBar(
                      SnackBar(
                        content: Text('ไม่สามารถสร้างไฟล์ PDF ได้: $e', style: GoogleFonts.sarabun()),
                        backgroundColor: Colors.red.shade700,
                      ),
                    );
                  }
                }
              },
              icon: const Icon(Icons.print_rounded),
              label: Text('พิมพ์ใบคำขอ (PDF)', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
            ),
          ],
        ),
      );

      if (mounted) Navigator.pop(context);
    } catch (e) {
      if (mounted) {
        setState(() {
          _isSubmitting = false;
          _errorMessage = e.toString();
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final fields = widget.formType['fields_schema'] as List? ?? [];
    final name = widget.formType['name'] ?? 'แบบฟอร์ม';
    final desc = widget.formType['description'] ?? '';

    // Group fields
    final Map<String, List<Map<String, dynamic>>> grouped = {};
    for (final raw in fields) {
      final f = Map<String, dynamic>.from(raw as Map);
      final grp = (f['group'] ?? 'ทั่วไป').toString();
      grouped.putIfAbsent(grp, () => []).add(f);
    }

    return Dialog(
      shape: _roundedRectangleBorder(),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 860, maxHeight: 880),
        child: Padding(
          padding: const EdgeInsets.all(24.0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Header
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: Colors.teal.shade50,
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: const Icon(Icons.description_rounded, color: Color(0xFF00695C), size: 28),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          name,
                          style: GoogleFonts.sarabun(fontSize: 20, fontWeight: FontWeight.bold),
                        ),
                        if (desc.isNotEmpty)
                          Text(
                            desc,
                            style: GoogleFonts.sarabun(fontSize: 13, color: Colors.grey.shade600),
                          ),
                      ],
                    ),
                  ),
                  IconButton(
                    onPressed: () => Navigator.pop(context),
                    icon: const Icon(Icons.close_rounded),
                  ),
                ],
              ),
              const Divider(height: 24),

              if (_errorMessage != null)
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.red.shade50,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: Colors.red.shade200),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.error_outline, color: Colors.red),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          _errorMessage!,
                          style: GoogleFonts.sarabun(color: Colors.red.shade900, fontSize: 13),
                        ),
                      ),
                    ],
                  ),
                ),

              // Form content
              Expanded(
                child: Form(
                  key: _formKey,
                  child: ListView(
                    children: [
                      for (final entry in grouped.entries) ...[
                        _buildGroupHeader(entry.key),
                        const SizedBox(height: 10),
                        Wrap(
                          spacing: 16,
                          runSpacing: 14,
                          children: entry.value.map((f) => _buildFieldWidget(f)).toList(),
                        ),
                        const SizedBox(height: 20),
                      ],
                    ],
                  ),
                ),
              ),

              const Divider(height: 24),

              // Bottom Actions
              Row(
                mainAxisAlignment: MainAxisAlignment.end,
                children: [
                  OutlinedButton(
                    onPressed: _isSubmitting ? null : () => Navigator.pop(context),
                    child: Text('ยกเลิก', style: GoogleFonts.sarabun()),
                  ),
                  const SizedBox(width: 12),
                  ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF00695C),
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
                    ),
                    onPressed: _isSubmitting ? null : _submitForm,
                    icon: _isSubmitting
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                          )
                        : const Icon(Icons.send_rounded),
                    label: Text(
                      _isSubmitting ? 'กำลังบันทึก...' : 'ยื่นคำขอและจัดพิมพ์',
                      style: GoogleFonts.sarabun(fontSize: 15, fontWeight: FontWeight.bold),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  ShapeBorder _roundedRectangleBorder() {
    return RoundedRectangleBorder(borderRadius: BorderRadius.circular(16));
  }

  Widget _buildGroupHeader(String title) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: const Color(0xFFF0FDF4),
        borderRadius: BorderRadius.circular(6),
        border: const Border(left: BorderSide(color: Color(0xFF00695C), width: 4)),
      ),
      child: Text(
        title,
        style: GoogleFonts.sarabun(
          fontSize: 15,
          fontWeight: FontWeight.bold,
          color: const Color(0xFF004D40),
        ),
      ),
    );
  }

  Widget _buildFieldWidget(Map<String, dynamic> f) {
    final name = f['name'] as String;
    final label = f['label'] as String;
    final type = (f['type'] ?? 'text').toString().toLowerCase();
    final required = f['required'] == true;
    final options = (f['options'] as List? ?? []).map((e) => e.toString()).toList();

    // Responsive width calculation
    double width = 380;
    if (type == 'multiline' || label.length > 25) {
      width = 780;
    } else if (type == 'date' || type == 'time' || type == 'number') {
      width = 240;
    }

    if (type == 'checkbox') {
      return SizedBox(
        width: 780,
        child: Container(
          decoration: BoxDecoration(
            color: (_values[name] == true) ? Colors.amber.shade50 : Colors.grey.shade50,
            borderRadius: BorderRadius.circular(8),
            border: Border.all(
              color: (_values[name] == true) ? Colors.amber.shade400 : Colors.grey.shade300,
            ),
          ),
          child: CheckboxListTile(
            title: Text(
              label,
              style: GoogleFonts.sarabun(
                fontWeight: FontWeight.bold,
                color: (_values[name] == true) ? Colors.amber.shade900 : Colors.black87,
              ),
            ),
            subtitle: (_values[name] == true)
                ? Text(
                    'คำขอนี้จะต้องเสนอผ่าน ผู้อำนวยการฯ เพื่อนำกราบเรียน ผู้พิพากษาหัวหน้าศาล สั่งการ',
                    style: GoogleFonts.sarabun(fontSize: 12.5, color: Colors.brown),
                  )
                : null,
            value: _values[name] == true,
            activeColor: const Color(0xFF00695C),
            onChanged: (val) {
              setState(() => _values[name] = val ?? false);
            },
          ),
        ),
      );
    }

    if (type == 'user_select') {
      final curVal = (_values[name] ?? '').toString();
      final validVal = _users.any((u) => '${u['id']}' == curVal) ? curVal : null;
      return SizedBox(
        width: 380,
        child: _isLoadingUsers
            ? InputDecorator(
                decoration: InputDecoration(
                  labelText: required ? '$label *' : label,
                  border: const OutlineInputBorder(),
                ),
                child: Row(
                  children: [
                    const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2)),
                    const SizedBox(width: 8),
                    Text('กำลังโหลดรายชื่อบุคลากร...', style: GoogleFonts.sarabun(fontSize: 13)),
                  ],
                ),
              )
            : DropdownButtonFormField<String>(
                isExpanded: true,
                initialValue: validVal,
                decoration: InputDecoration(
                  labelText: required ? '$label *' : label,
                  labelStyle: GoogleFonts.sarabun(),
                  border: const OutlineInputBorder(),
                  prefixIcon: const Icon(Icons.person_search_rounded, size: 19),
                  contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                ),
                items: _users.map((u) {
                  final uid = '${u['id']}';
                  final disp = (u['display_name'] ?? u['username'] ?? '').toString();
                  final pos = (u['position'] ?? '').toString();
                  return DropdownMenuItem<String>(
                    value: uid,
                    child: Text(
                      pos.isNotEmpty ? '$disp ($pos)' : disp,
                      overflow: TextOverflow.ellipsis,
                      style: GoogleFonts.sarabun(fontSize: 13.5),
                    ),
                  );
                }).toList(),
                onChanged: (val) {
                  setState(() => _values[name] = val ?? '');
                },
                validator: (v) {
                  if (required && (v == null || v.isEmpty)) {
                    return 'กรุณาเลือก $label';
                  }
                  if (name == 'witness_2_id' && v != null && v.isNotEmpty && v == (_values['witness_1_id'] ?? '').toString()) {
                    return 'พยานคนที่ 2 ต้องไม่ซ้ำกับพยานคนที่ 1';
                  }
                  return null;
                },
              ),
      );
    }

    if (type == 'select') {
      return SizedBox(
        width: width,
        child: DropdownButtonFormField<String>(
          value: options.contains(_values[name]) ? _values[name] : (options.isNotEmpty ? options.first : null),
          decoration: InputDecoration(
            labelText: required ? '$label *' : label,
            labelStyle: GoogleFonts.sarabun(),
            border: const OutlineInputBorder(),
            contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
          ),
          items: options
              .map((opt) => DropdownMenuItem(
                    value: opt,
                    child: Text(opt, style: GoogleFonts.sarabun()),
                  ))
              .toList(),
          onChanged: (val) {
            setState(() => _values[name] = val ?? '');
          },
          validator: required ? (v) => (v == null || v.isEmpty) ? 'กรุณาเลือก $label' : null : null,
        ),
      );
    }

    // Autocomplete enabled text field
    return SizedBox(
      width: width,
      child: Autocomplete<String>(
        initialValue: TextEditingValue(text: _controllers[name]?.text ?? ''),
        optionsBuilder: (TextEditingValue textEditingValue) async {
          if (textEditingValue.text.isEmpty) {
            final suggestions = await widget.api.fetchSuggestions(
              name,
              formCode: widget.formType['code'],
            );
            return suggestions.map((s) => s['value'].toString());
          }
          final suggestions = await widget.api.fetchSuggestions(
            name,
            formCode: widget.formType['code'],
            q: textEditingValue.text,
          );
          return suggestions.map((s) => s['value'].toString());
        },
        onSelected: (String selection) {
          _values[name] = selection;
          _controllers[name]?.text = selection;
        },
        fieldViewBuilder: (context, controller, focusNode, onFieldSubmitted) {
          // Keep internal and controller in sync
          controller.addListener(() {
            _values[name] = controller.text;
          });
          return TextFormField(
            controller: controller,
            focusNode: focusNode,
            maxLines: type == 'multiline' ? 3 : 1,
            keyboardType: type == 'number' ? TextInputType.number : TextInputType.text,
            decoration: InputDecoration(
              labelText: required ? '$label *' : label,
              labelStyle: GoogleFonts.sarabun(),
              border: const OutlineInputBorder(),
              suffixIcon: const Icon(Icons.history_rounded, size: 18, color: Colors.grey),
              contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
            ),
            validator: required ? (v) => (v == null || v.trim().isEmpty) ? 'กรุณากรอก $label' : null : null,
          );
        },
      ),
    );
  }
}
