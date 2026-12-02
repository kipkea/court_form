import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import 'package:court_shared_ui/court_shared_ui.dart';

import '../providers/form_provider.dart';
import '../services/eforms_studio_adapter.dart';
import 'dynamic_form_dialog.dart';
import 'eforms_admin_tab.dart';

class EformsCatalogTab extends StatefulWidget {
  final VoidCallback? onSwitchToApprovalsTab;

  const EformsCatalogTab({
    super.key,
    this.onSwitchToApprovalsTab,
  });

  @override
  State<EformsCatalogTab> createState() => _EformsCatalogTabState();
}

class _EformsCatalogTabState extends State<EformsCatalogTab> {
  final _searchCtrl = TextEditingController();
  List<Map<String, dynamic>> _categories = [];
  List<Map<String, dynamic>> _forms = [];
  String _selectedCategoryCode = 'ALL';
  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadData() async {
    final prov = Provider.of<FormProvider>(context, listen: false);
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final cats = await prov.apiService.fetchEformCategories(activeOnly: true);
      final forms = await prov.apiService.fetchEformTypes(activeOnly: true);

      if (!mounted) return;
      setState(() {
        _categories = cats;
        _forms = forms;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _errorMessage = e.toString();
      });
    }
  }

  void _openFormDialog(Map<String, dynamic> formSummary) async {
    final prov = Provider.of<FormProvider>(context, listen: false);
    final id = formSummary['id'] as int;

    // Fetch full schema with layout
    try {
      final detail = await prov.apiService.fetchEformTypeDetail(id);
      if (!mounted) return;
      await showDialog(
        context: context,
        barrierDismissible: false,
        builder: (_) => DynamicFormDialog(
          api: prov.apiService,
          formType: detail,
          onSubmitted: () {
            widget.onSwitchToApprovalsTab?.call();
          },
        ),
      );
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('เกิดข้อผิดพลาด: $e'), backgroundColor: Colors.red),
        );
      }
    }
  }

  void _openStudioDesigner() async {
    final prov = Provider.of<FormProvider>(context, listen: false);
    final adapter = EFormsStudioAdapter(
      api: prov.apiService,
      isUserAdmin: prov.isFormAdmin,
      userName: prov.currentUserName,
    );

    await showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => CourtDocumentStudioDialog(
        adapter: adapter,
      ),
    );

    _loadData();
  }

  void _openAdminManageModal() async {
    final prov = Provider.of<FormProvider>(context, listen: false);
    await showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => Dialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1000, maxHeight: 850),
          child: EformsAdminTab(
            api: prov.apiService,
            onClose: () => Navigator.pop(ctx),
            onChanged: _loadData,
          ),
        ),
      ),
    );
    _loadData();
  }

  @override
  Widget build(BuildContext context) {
    final prov = Provider.of<FormProvider>(context);
    final isAdmin = prov.isFormAdmin;

    final filteredForms = _forms.where((f) {
      final code = f['category_code'] ?? '';
      if (_selectedCategoryCode != 'ALL' && code != _selectedCategoryCode) {
        return false;
      }
      final q = _searchCtrl.text.trim().toLowerCase();
      if (q.isNotEmpty) {
        final name = (f['name'] ?? '').toString().toLowerCase();
        final desc = (f['description'] ?? '').toString().toLowerCase();
        if (!name.contains(q) && !desc.contains(q)) return false;
      }
      return true;
    }).toList();

    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      body: Column(
        children: [
          // Banner & Category Filter Bar
          Container(
            color: Colors.white,
            padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: Colors.teal.shade50,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Icon(Icons.dynamic_form_rounded, color: Color(0xFF00695C), size: 28),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'ระบบพิมพ์แบบฟอร์มราชการและคำขอ (Court eForms)',
                            style: GoogleFonts.sarabun(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.blueGrey.shade900),
                          ),
                          Text(
                            'เลือกกรอกแบบฟอร์มคำขอ ระบบจะช่วยบันทึกประวัติข้อความ (Autocomplete) และจัดพิมพ์ออกเป็นกระดาษแม่นยำ',
                            style: GoogleFonts.sarabun(fontSize: 13, color: Colors.blueGrey.shade600),
                          ),
                        ],
                      ),
                    ),
                    if (isAdmin) ...[
                      OutlinedButton.icon(
                        style: OutlinedButton.styleFrom(
                          foregroundColor: const Color(0xFF00695C),
                          side: const BorderSide(color: Color(0xFF00695C)),
                          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                        ),
                        onPressed: _openAdminManageModal,
                        icon: const Icon(Icons.settings_suggest_rounded, size: 20),
                        label: Text('กำหนดแบบฟอร์ม & หมวดหมู่ (Admin)', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                      ),
                      const SizedBox(width: 8),
                      ElevatedButton.icon(
                        style: ElevatedButton.styleFrom(
                          backgroundColor: const Color(0xFF00695C),
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                        ),
                        onPressed: _openStudioDesigner,
                        icon: const Icon(Icons.draw_rounded, size: 20),
                        label: Text('Document Studio Editor', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                      ),
                    ],
                  ],
                ),
                const SizedBox(height: 16),

                // Search & Filter Row
                Row(
                  children: [
                    Expanded(
                      flex: 2,
                      child: TextField(
                        controller: _searchCtrl,
                        onChanged: (_) => setState(() {}),
                        decoration: InputDecoration(
                          hintText: 'ค้นหาชื่อแบบฟอร์ม หรือคำสำคัญ...',
                          hintStyle: GoogleFonts.sarabun(),
                          prefixIcon: const Icon(Icons.search_rounded),
                          contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                          filled: true,
                          fillColor: const Color(0xFFF1F5F9),
                          border: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(10),
                            borderSide: BorderSide.none,
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(width: 14),
                    IconButton(
                      tooltip: 'รีเฟรชข้อมูล',
                      onPressed: _loadData,
                      icon: const Icon(Icons.refresh_rounded),
                    ),
                  ],
                ),
                const SizedBox(height: 12),

                // Category Filter Pills
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: Row(
                    children: [
                      _buildCategoryChip('ALL', 'ทั้งหมด (${_forms.length})', Icons.apps_rounded),
                      for (final cat in _categories)
                        _buildCategoryChip(
                          cat['code'],
                          '${cat['name']} (${cat['forms_count'] ?? 0})',
                          _iconFromName(cat['icon']),
                        ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const Divider(height: 1),

          // Main Grid of Forms
          Expanded(
            child: _isLoading
                ? const Center(child: CircularProgressIndicator())
                : _errorMessage != null
                    ? Center(
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            const Icon(Icons.error_outline, size: 48, color: Colors.red),
                            const SizedBox(height: 12),
                            Text('เกิดข้อผิดพลาดในการโหลดแบบฟอร์ม: $_errorMessage', style: GoogleFonts.sarabun()),
                            const SizedBox(height: 12),
                            ElevatedButton(onPressed: _loadData, child: Text('ลองใหม่', style: GoogleFonts.sarabun())),
                          ],
                        ),
                      )
                    : filteredForms.isEmpty
                        ? Center(
                            child: Column(
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                Icon(Icons.folder_open_rounded, size: 64, color: Colors.grey.shade400),
                                const SizedBox(height: 12),
                                Text('ไม่พบแบบฟอร์มในหมวดหมู่นี้', style: GoogleFonts.sarabun(fontSize: 16, color: Colors.grey.shade600)),
                              ],
                            ),
                          )
                        : GridView.builder(
                            padding: const EdgeInsets.all(24),
                            gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                              maxCrossAxisExtent: 420,
                              mainAxisExtent: 220,
                              crossAxisSpacing: 18,
                              mainAxisSpacing: 18,
                            ),
                            itemCount: filteredForms.length,
                            itemBuilder: (ctx, idx) {
                              final f = filteredForms[idx];
                              return _buildFormCard(f);
                            },
                          ),
          ),
        ],
      ),
    );
  }

  Widget _buildCategoryChip(String code, String label, IconData icon) {
    final active = _selectedCategoryCode == code;
    return Padding(
      padding: const EdgeInsets.only(right: 8.0),
      child: FilterChip(
        avatar: Icon(icon, size: 16, color: active ? Colors.white : Colors.teal.shade800),
        label: Text(label, style: GoogleFonts.sarabun(fontSize: 13, fontWeight: active ? FontWeight.bold : FontWeight.normal)),
        selected: active,
        selectedColor: const Color(0xFF00695C),
        labelStyle: TextStyle(color: active ? Colors.white : Colors.blueGrey.shade800),
        backgroundColor: const Color(0xFFF1F5F9),
        showCheckmark: false,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20), side: BorderSide.none),
        onSelected: (val) {
          setState(() => _selectedCategoryCode = code);
        },
      ),
    );
  }

  Widget _buildFormCard(Map<String, dynamic> f) {
    final name = f['name'] ?? '';
    final desc = f['description'] ?? '';
    final isVehicle = f['is_vehicle_form'] == true;
    final requiresApproval = f['requires_approval'] == true;
    final catName = f['category_name'] ?? '';

    return Card(
      elevation: 1,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      color: Colors.white,
      child: InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: () => _openFormDialog(f),
        child: Padding(
          padding: const EdgeInsets.all(18.0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: isVehicle ? Colors.blue.shade50 : Colors.teal.shade50,
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Icon(
                      isVehicle ? Icons.directions_car_rounded : Icons.description_rounded,
                      color: isVehicle ? Colors.blue.shade800 : const Color(0xFF00695C),
                      size: 24,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          catName,
                          style: GoogleFonts.sarabun(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.blueGrey.shade500),
                        ),
                        Text(
                          name,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: GoogleFonts.sarabun(fontSize: 16, fontWeight: FontWeight.bold, color: Colors.blueGrey.shade900),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Expanded(
                child: Text(
                  desc.isNotEmpty ? desc : 'แบบฟอร์มมาตรฐานประจำศาลแขวงเชียงดาว',
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: GoogleFonts.sarabun(fontSize: 13, color: Colors.blueGrey.shade600),
                ),
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  if (requiresApproval)
                    Container(
                      margin: const EdgeInsets.only(right: 6),
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        color: Colors.amber.shade50,
                        borderRadius: BorderRadius.circular(6),
                        border: Border.all(color: Colors.amber.shade300),
                      ),
                      child: Row(
                        children: [
                          Icon(Icons.rule_rounded, size: 12, color: Colors.amber.shade900),
                          const SizedBox(width: 4),
                          Text('มีระบบอนุมัติ', style: GoogleFonts.sarabun(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.amber.shade900)),
                        ],
                      ),
                    ),
                  const Spacer(),
                  ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF00695C),
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                    onPressed: () => _openFormDialog(f),
                    icon: const Icon(Icons.edit_document, size: 16),
                    label: Text('กรอกแบบฟอร์ม', style: GoogleFonts.sarabun(fontSize: 13, fontWeight: FontWeight.bold)),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  IconData _iconFromName(dynamic iconName) {
    final str = iconName?.toString() ?? '';
    switch (str) {
      case 'directions_car':
        return Icons.directions_car_rounded;
      case 'account_balance_wallet':
        return Icons.account_balance_wallet_rounded;
      case 'favorite':
        return Icons.favorite_rounded;
      case 'description':
        return Icons.description_rounded;
      case 'airport_shuttle':
        return Icons.airport_shuttle_rounded;
      case 'local_shipping':
        return Icons.local_shipping_rounded;
      default:
        return Icons.folder_rounded;
    }
  }
}
