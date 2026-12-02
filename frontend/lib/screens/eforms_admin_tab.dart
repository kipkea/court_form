import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../services/api_service.dart';

class EformsAdminTab extends StatefulWidget {
  final ApiService api;
  final VoidCallback? onClose;
  final VoidCallback? onChanged;

  const EformsAdminTab({
    super.key,
    required this.api,
    this.onClose,
    this.onChanged,
  });

  @override
  State<EformsAdminTab> createState() => _EformsAdminTabState();
}

class _EformsAdminTabState extends State<EformsAdminTab> with SingleTickerProviderStateMixin {
  late TabController _tabController;
  List<Map<String, dynamic>> _categories = [];
  List<Map<String, dynamic>> _forms = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
    _loadData();
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _loadData() async {
    setState(() => _isLoading = true);
    try {
      final cats = await widget.api.fetchEformCategories();
      final forms = await widget.api.fetchEformTypes();
      if (!mounted) return;
      setState(() {
        _categories = cats;
        _forms = forms;
        _isLoading = false;
      });
    } catch (_) {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  void _openAddCategoryModal() async {
    final codeCtrl = TextEditingController();
    final nameCtrl = TextEditingController();
    final descCtrl = TextEditingController();

    await showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('เพิ่มหมวดหมู่งานแบบฟอร์ม', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
        content: SizedBox(
          width: 440,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: codeCtrl,
                decoration: const InputDecoration(labelText: 'รหัสหมวดหมู่ (เช่น HR, GENERAL) *', border: OutlineInputBorder()),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: nameCtrl,
                decoration: const InputDecoration(labelText: 'ชื่อหมวดหมู่ (เช่น สวัสดิการบุคคล) *', border: OutlineInputBorder()),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: descCtrl,
                decoration: const InputDecoration(labelText: 'คำอธิบายหมวดหมู่งาน', border: OutlineInputBorder()),
              ),
            ],
          ),
        ),
        actions: [
          OutlinedButton(onPressed: () => Navigator.pop(ctx), child: Text('ยกเลิก', style: GoogleFonts.sarabun())),
          ElevatedButton(
            onPressed: () async {
              if (codeCtrl.text.isEmpty || nameCtrl.text.isEmpty) return;
              await widget.api.createEformCategory({
                'code': codeCtrl.text.trim().toUpperCase(),
                'name': nameCtrl.text.trim(),
                'description': descCtrl.text.trim(),
                'sort_order': _categories.length + 1,
              });
              if (mounted) Navigator.pop(ctx);
              _loadData();
              widget.onChanged?.call();
            },
            child: Text('บันทึก', style: GoogleFonts.sarabun()),
          ),
        ],
      ),
    );
  }

  void _openAddCustomFormModal() async {
    final codeCtrl = TextEditingController();
    final nameCtrl = TextEditingController();
    final descCtrl = TextEditingController();
    int? selectedCatId = _categories.isNotEmpty ? _categories.first['id'] as int : null;
    bool reqApproval = false;

    // Default dynamic fields builder
    List<Map<String, dynamic>> dynamicFields = [
      {'name': 'applicant_name', 'label': 'ชื่อผู้ยื่นคำขอ', 'type': 'text', 'required': true, 'group': 'ข้อมูลทั่วไป'},
      {'name': 'purpose_text', 'label': 'วัตถุประสงค์ / รายละเอียด', 'type': 'multiline', 'required': true, 'group': 'ข้อมูลทั่วไป'},
    ];

    await showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModalState) => AlertDialog(
          title: Text('สร้างแบบฟอร์มกำหนดเอง (Custom Form)', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
          content: SizedBox(
            width: 620,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: codeCtrl,
                          decoration: const InputDecoration(labelText: 'รหัสแบบฟอร์ม (เช่น FORM_A) *', border: OutlineInputBorder()),
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: DropdownButtonFormField<int>(
                          value: selectedCatId,
                          decoration: const InputDecoration(labelText: 'หมวดหมู่งาน', border: OutlineInputBorder()),
                          items: _categories.map((c) => DropdownMenuItem<int>(value: c['id'] as int, child: Text(c['name'] as String, style: GoogleFonts.sarabun()))).toList(),
                          onChanged: (v) => setModalState(() => selectedCatId = v),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: nameCtrl,
                    decoration: const InputDecoration(labelText: 'ชื่อแบบฟอร์ม *', border: OutlineInputBorder()),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: descCtrl,
                    decoration: const InputDecoration(labelText: 'คำอธิบายแบบฟอร์ม', border: OutlineInputBorder()),
                  ),
                  const SizedBox(height: 12),
                  CheckboxListTile(
                    title: Text('ต้องผ่านการพิจารณาอนุมัติ (Workflow Approval)', style: GoogleFonts.sarabun()),
                    value: reqApproval,
                    onChanged: (v) => setModalState(() => reqApproval = v ?? false),
                  ),
                  const Divider(height: 20),
                  Row(
                    children: [
                      Text('ช่องข้อมูลที่ต้องการให้บันทึก (${dynamicFields.length} ช่อง):', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                      const Spacer(),
                      TextButton.icon(
                        onPressed: () {
                          setModalState(() {
                            final idx = dynamicFields.length + 1;
                            dynamicFields.add({
                              'name': 'field_$idx',
                              'label': 'ช่องข้อมูลที่ $idx',
                              'type': 'text',
                              'required': false,
                              'group': 'ข้อมูลทั่วไป',
                            });
                          });
                        },
                        icon: const Icon(Icons.add_rounded, size: 16),
                        label: Text('เพิ่มช่องกรอกข้อมูล', style: GoogleFonts.sarabun()),
                      ),
                    ],
                  ),
                  for (int i = 0; i < dynamicFields.length; i++)
                    Container(
                      margin: const EdgeInsets.only(bottom: 8),
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(color: Colors.grey.shade50, borderRadius: BorderRadius.circular(8)),
                      child: Row(
                        children: [
                          Expanded(
                            child: TextFormField(
                              initialValue: dynamicFields[i]['label'],
                              decoration: InputDecoration(labelText: 'ชื่อช่องที่ ${i + 1}', border: const OutlineInputBorder(), isDense: true),
                              onChanged: (v) => dynamicFields[i]['label'] = v,
                            ),
                          ),
                          const SizedBox(width: 8),
                          DropdownButton<String>(
                            value: dynamicFields[i]['type'],
                            items: const [
                              DropdownMenuItem(value: 'text', child: Text('ข้อความ')),
                              DropdownMenuItem(value: 'number', child: Text('ตัวเลข')),
                              DropdownMenuItem(value: 'date', child: Text('วันที่')),
                              DropdownMenuItem(value: 'multiline', child: Text('ข้อความยาว')),
                            ],
                            onChanged: (v) => setModalState(() => dynamicFields[i]['type'] = v ?? 'text'),
                          ),
                          IconButton(
                            icon: const Icon(Icons.delete_outline, color: Colors.red),
                            onPressed: () => setModalState(() => dynamicFields.removeAt(i)),
                          ),
                        ],
                      ),
                    ),
                ],
              ),
            ),
          ),
          actions: [
            OutlinedButton(onPressed: () => Navigator.pop(ctx), child: Text('ยกเลิก', style: GoogleFonts.sarabun())),
            ElevatedButton(
              onPressed: () async {
                if (codeCtrl.text.isEmpty || nameCtrl.text.isEmpty) return;
                await widget.api.createEformType({
                  'code': codeCtrl.text.trim().toUpperCase(),
                  'name': nameCtrl.text.trim(),
                  'category': selectedCatId,
                  'description': descCtrl.text.trim(),
                  'fields_schema': dynamicFields,
                  'requires_approval': reqApproval,
                  'layout_json': {
                    'width_mm': 210.0,
                    'height_mm': 297.0,
                    'elements': [
                      {
                        'id': 'el_title',
                        'type': 'text',
                        'x_mm': 20.0,
                        'y_mm': 25.0,
                        'width_mm': 170.0,
                        'height_mm': 10.0,
                        'content': nameCtrl.text.trim(),
                        'fontSize': 18.0,
                        'fontWeight': 'bold',
                        'textAlign': 'center',
                      },
                    ],
                  },
                });
                if (mounted) Navigator.pop(ctx);
                _loadData();
                widget.onChanged?.call();
              },
              child: Text('สร้างแบบฟอร์ม', style: GoogleFonts.sarabun()),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        // Top header
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          decoration: const BoxDecoration(
            color: Color(0xFF004D40),
            borderRadius: BorderRadius.vertical(top: Radius.circular(16)),
          ),
          child: Row(
            children: [
              const Icon(Icons.admin_panel_settings_rounded, color: Colors.white, size: 26),
              const SizedBox(width: 10),
              Text(
                'ผู้ดูแลระบบ: กำหนดแบบฟอร์มและหมวดหมู่งาน (eForms Admin)',
                style: GoogleFonts.sarabun(fontSize: 18, fontWeight: FontWeight.bold, color: Colors.white),
              ),
              const Spacer(),
              IconButton(
                onPressed: widget.onClose,
                icon: const Icon(Icons.close_rounded, color: Colors.white),
              ),
            ],
          ),
        ),
        TabBar(
          controller: _tabController,
          labelColor: const Color(0xFF00695C),
          indicatorColor: const Color(0xFF00695C),
          labelStyle: GoogleFonts.sarabun(fontWeight: FontWeight.bold),
          tabs: const [
            Tab(text: '1. จัดการแบบฟอร์มทั้งหมด (Forms Schema)'),
            Tab(text: '2. จัดการหมวดหมู่งาน (Categories)'),
          ],
        ),
        Expanded(
          child: _isLoading
              ? const Center(child: CircularProgressIndicator())
              : TabBarView(
                  controller: _tabController,
                  children: [
                    _buildFormsList(),
                    _buildCategoriesList(),
                  ],
                ),
        ),
      ],
    );
  }

  Widget _buildFormsList() {
    return Padding(
      padding: const EdgeInsets.all(16.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text('รายการแบบฟอร์มในระบบ (${_forms.length} แบบ)', style: GoogleFonts.sarabun(fontSize: 16, fontWeight: FontWeight.bold)),
              ElevatedButton.icon(
                style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFF00695C), foregroundColor: Colors.white),
                onPressed: _openAddCustomFormModal,
                icon: const Icon(Icons.add_rounded),
                label: Text('สร้างแบบฟอร์มใหม่', style: GoogleFonts.sarabun()),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Expanded(
            child: ListView.builder(
              itemCount: _forms.length,
              itemBuilder: (ctx, idx) {
                final f = _forms[idx];
                return Card(
                  margin: const EdgeInsets.only(bottom: 10),
                  child: ListTile(
                    leading: const Icon(Icons.description_rounded, color: Color(0xFF00695C)),
                    title: Text(f['name'] ?? '', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                    subtitle: Text('รหัส: ${f['code']} | หมวด: ${f['category_name'] ?? '-'}', style: GoogleFonts.sarabun()),
                    trailing: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        IconButton(
                          tooltip: 'คัดลอกแบบฟอร์ม',
                          icon: const Icon(Icons.copy_rounded, size: 20),
                          onPressed: () async {
                            await widget.api.duplicateEformType(f['id']);
                            _loadData();
                            widget.onChanged?.call();
                          },
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildCategoriesList() {
    return Padding(
      padding: const EdgeInsets.all(16.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text('หมวดหมู่งาน (${_categories.length} หมวด)', style: GoogleFonts.sarabun(fontSize: 16, fontWeight: FontWeight.bold)),
              ElevatedButton.icon(
                style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFF00695C), foregroundColor: Colors.white),
                onPressed: _openAddCategoryModal,
                icon: const Icon(Icons.add_rounded),
                label: Text('เพิ่มหมวดหมู่ใหม่', style: GoogleFonts.sarabun()),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Expanded(
            child: ListView.builder(
              itemCount: _categories.length,
              itemBuilder: (ctx, idx) {
                final c = _categories[idx];
                return Card(
                  margin: const EdgeInsets.only(bottom: 10),
                  child: ListTile(
                    leading: const Icon(Icons.folder_rounded, color: Colors.amber),
                    title: Text(c['name'] ?? '', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                    subtitle: Text('รหัส: ${c['code']} | จำนวนแบบฟอร์ม: ${c['forms_count'] ?? 0}', style: GoogleFonts.sarabun()),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}
