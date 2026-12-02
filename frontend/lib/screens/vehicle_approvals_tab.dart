import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';

import '../providers/form_provider.dart';
import '../services/web_helper.dart';

class VehicleApprovalsTab extends StatefulWidget {
  final int? initialSubmissionId;

  const VehicleApprovalsTab({
    super.key,
    this.initialSubmissionId,
  });

  @override
  State<VehicleApprovalsTab> createState() => _VehicleApprovalsTabState();
}

class _VehicleApprovalsTabState extends State<VehicleApprovalsTab> with SingleTickerProviderStateMixin {
  late TabController _tabController;
  final _searchCtrl = TextEditingController();

  List<Map<String, dynamic>> _submissions = [];
  List<Map<String, dynamic>> _vehicles = [];
  List<Map<String, dynamic>> _drivers = [];
  String _formFilter = 'ALL';
  bool _handledInitialDeepLink = false;

  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 3, vsync: this);
    _loadAllData();
  }

  @override
  void dispose() {
    _tabController.dispose();
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadAllData() async {
    final prov = Provider.of<FormProvider>(context, listen: false);
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final subs = await prov.apiService.fetchSubmissions();
      final vehs = await prov.apiService.fetchVehicles();
      final drvs = await prov.apiService.fetchDrivers();

      if (!mounted) return;
      setState(() {
        _submissions = subs;
        _vehicles = vehs;
        _drivers = drvs;
        _isLoading = false;
      });

      // หากเปิดมาจาก Hot Link ใน Court Mailbox (?submission_id=...) ให้เปิดหน้าดำเนินการทันที
      if (!_handledInitialDeepLink && widget.initialSubmissionId != null) {
        _handledInitialDeepLink = true;
        final target = subs.where((s) => s['id'] == widget.initialSubmissionId).firstOrNull;
        if (target != null) {
          WidgetsBinding.instance.addPostFrameCallback((_) {
            if (!mounted) return;
            final st = (target['status'] ?? '').toString();
            if (st == 'PENDING_WITNESSES') {
              _openWitnessAcknowledgeModal(target);
            } else if (st == 'PENDING_DIRECTOR') {
              _openApprovalModal(target, true);
            } else if (st == 'PENDING_CHIEF') {
              _openApprovalModal(target, false);
            }
          });
        }
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _errorMessage = e.toString();
      });
    }
  }

  Future<void> _openWitnessAcknowledgeModal(Map<String, dynamic> subSummary) async {
    final prov = Provider.of<FormProvider>(context, listen: false);
    final id = subSummary['id'] as int;
    final detail = await prov.apiService.fetchSubmissionDetail(id);
    if (!mounted) return;

    final meId = prov.user?['id'];
    final w1Id = detail['witness_1'];
    final w2Id = detail['witness_2'];
    final w1Ok = detail['witness_1_approved'] == true;
    final w2Ok = detail['witness_2_approved'] == true;
    int? chosenSlot;
    if (meId != null && w1Id == meId && !w1Ok) {
      chosenSlot = 1;
    } else if (meId != null && w2Id == meId && !w2Ok) {
      chosenSlot = 2;
    } else if (!w1Ok) {
      chosenSlot = 1;
    } else if (!w2Ok) {
      chosenSlot = 2;
    }

    final commentCtrl = TextEditingController(text: 'รับทราบและยืนยันข้อเท็จจริงในฐานะพยาน');
    bool isSaving = false;

    await showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModalState) => AlertDialog(
          title: Row(
            children: [
              const Icon(Icons.how_to_reg_rounded, color: Color(0xFF00695C)),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  'ยืนยันรับทราบในฐานะพยาน',
                  style: GoogleFonts.sarabun(fontWeight: FontWeight.bold),
                ),
              ),
            ],
          ),
          content: SizedBox(
            width: 520,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(color: Colors.teal.shade50, borderRadius: BorderRadius.circular(8)),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('${detail['form_type_name'] ?? ''} (${detail['submission_no']})', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                      const SizedBox(height: 4),
                      Text('ผู้เสนอ: ${detail['requester_name']} (${detail['requester_position']})', style: GoogleFonts.sarabun()),
                      Text('รายละเอียด: ${detail['purpose_summary']}', style: GoogleFonts.sarabun()),
                      const SizedBox(height: 8),
                      Wrap(
                        spacing: 8,
                        runSpacing: 6,
                        children: [
                          Chip(
                            avatar: Icon(w1Ok ? Icons.check_circle : Icons.hourglass_top, size: 16, color: w1Ok ? Colors.teal : Colors.orange),
                            label: Text('พยาน 1: ${detail['witness_1_name'] ?? '-'} (${w1Ok ? 'รับทราบแล้ว' : 'รอรับทราบ'})', style: GoogleFonts.sarabun(fontSize: 12)),
                          ),
                          Chip(
                            avatar: Icon(w2Ok ? Icons.check_circle : Icons.hourglass_top, size: 16, color: w2Ok ? Colors.teal : Colors.orange),
                            label: Text('พยาน 2: ${detail['witness_2_name'] ?? '-'} (${w2Ok ? 'รับทราบแล้ว' : 'รอรับทราบ'})', style: GoogleFonts.sarabun(fontSize: 12)),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 14),
                Text('หมายเหตุการรับทราบ:', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                const SizedBox(height: 6),
                TextField(
                  controller: commentCtrl,
                  maxLines: 2,
                  decoration: const InputDecoration(border: OutlineInputBorder()),
                ),
                const SizedBox(height: 8),
                Text(
                  'เมื่อพยานทั้ง 2 คนยืนยันรับทราบครบถ้วน ระบบจะส่งเรื่องเสนอผู้อำนวยการฯ พร้อมแจ้งเตือนทาง Court Mailbox โดยอัตโนมัติ',
                  style: GoogleFonts.sarabun(fontSize: 12.5, color: Colors.blueGrey.shade600),
                ),
              ],
            ),
          ),
          actions: [
            OutlinedButton(
              onPressed: isSaving ? null : () => Navigator.pop(ctx),
              child: Text('ยกเลิก', style: GoogleFonts.sarabun()),
            ),
            ElevatedButton.icon(
              style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFF00695C), foregroundColor: Colors.white),
              onPressed: isSaving || chosenSlot == null
                  ? null
                  : () async {
                      setModalState(() => isSaving = true);
                      await prov.apiService.performSubmissionAction(id, {
                        'action': 'witness_acknowledge',
                        'witness_slot': chosenSlot,
                        'comment': commentCtrl.text.trim(),
                      });
                      if (ctx.mounted) Navigator.pop(ctx);
                      _loadAllData();
                    },
              icon: isSaving
                  ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : const Icon(Icons.verified_user_rounded),
              label: Text('ยืนยันรับทราบเป็นพยานคนที่ ${chosenSlot ?? ''}', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
            ),
          ],
        ),
      ),
    );
    commentCtrl.dispose();
  }

  // Action Dialog for Director / Chief Judge
  void _openApprovalModal(Map<String, dynamic> subSummary, bool isDirector) async {
    final prov = Provider.of<FormProvider>(context, listen: false);
    final id = subSummary['id'] as int;

    // Fetch detail
    final detail = await prov.apiService.fetchSubmissionDetail(id);
    if (!mounted) return;

    final isVehicleForm = detail['is_vehicle_form'] == true;
    int? selectedVehicleId = detail['vehicle'] ?? (_vehicles.isNotEmpty ? _vehicles.first['id'] as int : null);
    int? selectedDriverId = detail['driver'] ?? (_drivers.isNotEmpty ? _drivers.first['id'] as int : null);
    final defaultComment = isDirector
        ? (isVehicleForm ? 'เห็นควรจัดรถตามเสนอ' : 'ทราบ\nให้เพิ่มรายงานและหมายเหตุในระบบฯ')
        : 'อนุญาต';
    final commentCtrl = TextEditingController(text: defaultComment);
    bool isSaving = false;

    await showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModalState) {
          final isOutOfJur = detail['is_out_of_jurisdiction'] == true;
          return AlertDialog(
            title: Row(
              children: [
                Icon(
                  isDirector ? Icons.assignment_ind_rounded : Icons.gavel_rounded,
                  color: const Color(0xFF00695C),
                ),
                const SizedBox(width: 10),
                Text(
                  isDirector ? 'ผู้อำนวยการฯ พิจารณาสั่งการ' : 'ผู้พิพากษาหัวหน้าศาล สั่งการ',
                  style: GoogleFonts.sarabun(fontWeight: FontWeight.bold),
                ),
              ],
            ),
            content: SizedBox(
              width: 580,
              child: SingleChildScrollView(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: Colors.blueGrey.shade50,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('เลขที่คำขอ: ${detail['submission_no']}', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                          Text('ผู้ขอ: ${detail['requester_name']} (${detail['requester_position']})', style: GoogleFonts.sarabun()),
                          Text('สถานที่: ${detail['destination_summary']}', style: GoogleFonts.sarabun()),
                          Text('วัตถุประสงค์: ${detail['purpose_summary']}', style: GoogleFonts.sarabun()),
                          if (isOutOfJur)
                            Container(
                              margin: const EdgeInsets.only(top: 6),
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                              decoration: BoxDecoration(
                                color: Colors.orange.shade100,
                                borderRadius: BorderRadius.circular(4),
                              ),
                              child: Text(
                                '⚠️ ออกนอกเขตอำนาจศาล (ต้องเสนอ ผอ. ถึงหัวหน้าศาล)',
                                style: GoogleFonts.sarabun(fontSize: 12, fontWeight: FontWeight.bold, color: Colors.brown.shade900),
                              ),
                            ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 16),

                    if (isDirector && isVehicleForm) ...[
                      Text('เลือกรถที่จัดให้:', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                      const SizedBox(height: 6),
                      DropdownButtonFormField<int>(
                        value: selectedVehicleId,
                        decoration: const InputDecoration(border: OutlineInputBorder(), contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10)),
                        items: _vehicles.map((v) {
                          return DropdownMenuItem<int>(
                            value: v['id'] as int,
                            child: Text(
                              '${v['license_plate']} - ${v['brand']} ${v['model']} (${v['vehicle_type_name']}) - เลขไมล์ ${v['current_mileage']} กม.',
                              style: GoogleFonts.sarabun(fontSize: 13),
                            ),
                          );
                        }).toList(),
                        onChanged: (val) => setModalState(() => selectedVehicleId = val),
                      ),
                      const SizedBox(height: 14),

                      Text('พนักงานขับรถที่มอบหมาย:', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                      const SizedBox(height: 6),
                      DropdownButtonFormField<int>(
                        value: selectedDriverId,
                        decoration: const InputDecoration(border: OutlineInputBorder(), contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10)),
                        items: _drivers.map((d) {
                          return DropdownMenuItem<int>(
                            value: d['id'] as int,
                            child: Text('${d['full_name']} (${d['phone_number']})', style: GoogleFonts.sarabun(fontSize: 13)),
                          );
                        }).toList(),
                        onChanged: (val) => setModalState(() => selectedDriverId = val),
                      ),
                      const SizedBox(height: 14),
                    ],

                    Text('ความเห็น / คำสั่ง:', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                    const SizedBox(height: 6),
                    TextField(
                      controller: commentCtrl,
                      maxLines: 2,
                      decoration: const InputDecoration(border: OutlineInputBorder()),
                    ),
                  ],
                ),
              ),
            ),
            actions: [
              OutlinedButton(
                onPressed: isSaving ? null : () => Navigator.pop(ctx),
                child: Text('ยกเลิก', style: GoogleFonts.sarabun()),
              ),
              OutlinedButton(
                style: OutlinedButton.styleFrom(foregroundColor: Colors.red),
                onPressed: isSaving
                    ? null
                    : () async {
                        setModalState(() => isSaving = true);
                        await prov.apiService.performSubmissionAction(id, {
                          'action': 'reject',
                          'comment': commentCtrl.text,
                        });
                        if (mounted) Navigator.pop(ctx);
                        _loadAllData();
                      },
                child: Text('ไม่อนุมัติ', style: GoogleFonts.sarabun()),
              ),
              ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF00695C),
                  foregroundColor: Colors.white,
                ),
                onPressed: isSaving
                    ? null
                    : () async {
                        setModalState(() => isSaving = true);
                        final actionName = isDirector ? 'director_approve' : 'chief_approve';
                        await prov.apiService.performSubmissionAction(id, {
                          'action': actionName,
                          'comment': commentCtrl.text,
                          if (isVehicleForm) 'assigned_vehicle': selectedVehicleId,
                          if (isVehicleForm) 'assigned_driver': selectedDriverId,
                        });
                        if (mounted) Navigator.pop(ctx);
                        _loadAllData();
                      },
                icon: isSaving ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Icon(Icons.check_rounded),
                label: Text(
                  isDirector && isOutOfJur ? 'เห็นชอบและเสนอต่อหัวหน้าศาล' : 'อนุมัติคำขอ',
                  style: GoogleFonts.sarabun(fontWeight: FontWeight.bold),
                ),
              ),
            ],
          );
        },
      ),
    );
  }

  // Modal for Recording Return Mileage & Fuel
  void _openCompleteTripModal(Map<String, dynamic> subSummary) async {
    final prov = Provider.of<FormProvider>(context, listen: false);
    final id = subSummary['id'] as int;
    final detail = await prov.apiService.fetchSubmissionDetail(id);
    if (!mounted) return;

    final trip = detail['trip'] as Map? ?? {};
    final startMileage = (trip['start_mileage'] ?? 0.0).toDouble();

    final endMileageCtrl = TextEditingController(text: (startMileage + 50.0).toStringAsFixed(0));
    final fuelLitersCtrl = TextEditingController(text: '');
    final fuelAmountCtrl = TextEditingController(text: '');
    final stationCtrl = TextEditingController(text: 'ปตท. เชียงดาว');
    final receiptCtrl = TextEditingController(text: '');
    final notesCtrl = TextEditingController(text: '');

    bool certDriver = true;
    bool certRequester = true;
    bool isSaving = false;

    await showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModalState) {
          final endVal = double.tryParse(endMileageCtrl.text) ?? startMileage;
          final diff = (endVal - startMileage).clamp(0.0, 99999.0);

          return AlertDialog(
            title: Row(
              children: [
                const Icon(Icons.speed_rounded, color: Color(0xFF00695C)),
                const SizedBox(width: 10),
                Text('บันทึกเลขไมล์และน้ำมันเมื่อกลับถึง (สิ้นสุดภารกิจ)', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
              ],
            ),
            content: SizedBox(
              width: 560,
              child: SingleChildScrollView(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(color: Colors.teal.shade50, borderRadius: BorderRadius.circular(8)),
                      child: Row(
                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text('รถคันที่ใช้: ${detail['assigned_vehicle_plate'] ?? '-'}', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                                Text('พนักงานขับรถ: ${detail['assigned_driver_name'] ?? '-'}', style: GoogleFonts.sarabun()),
                              ],
                            ),
                          ),
                          Column(
                            crossAxisAlignment: CrossAxisAlignment.end,
                            children: [
                              Text('ไมล์ก่อนออกเดินทาง', style: GoogleFonts.sarabun(fontSize: 12, color: Colors.blueGrey.shade600)),
                              Text('${NumberFormat("#,##0").format(startMileage)} กม.', style: GoogleFonts.sarabun(fontSize: 16, fontWeight: FontWeight.bold, color: Colors.teal.shade800)),
                            ],
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 16),

                    // Return Mileage Input
                    Row(
                      children: [
                        Expanded(
                          child: TextField(
                            controller: endMileageCtrl,
                            keyboardType: TextInputType.number,
                            decoration: const InputDecoration(
                              labelText: 'เลขไมล์เมื่อกลับถึง (กม.) *',
                              border: OutlineInputBorder(),
                              suffixText: 'กม.',
                            ),
                            onChanged: (_) => setModalState(() {}),
                          ),
                        ),
                        const SizedBox(width: 14),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                          decoration: BoxDecoration(color: Colors.amber.shade50, borderRadius: BorderRadius.circular(8), border: Border.all(color: Colors.amber.shade300)),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.end,
                            children: [
                              Text('ระยะทางที่ใช้จริง', style: GoogleFonts.sarabun(fontSize: 11, color: Colors.brown)),
                              Text('+ ${NumberFormat("#,##0").format(diff)} กม.', style: GoogleFonts.sarabun(fontSize: 18, fontWeight: FontWeight.bold, color: Colors.amber.shade900)),
                            ],
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 16),

                    // Fuel Log Section
                    Text('บันทึกการเติมน้ำมันเชื้อเพลิง (ถ้ามี):', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        Expanded(
                          child: TextField(
                            controller: fuelLitersCtrl,
                            keyboardType: TextInputType.number,
                            decoration: const InputDecoration(labelText: 'จำนวนลิตร', border: OutlineInputBorder(), suffixText: 'ลิตร'),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: TextField(
                            controller: fuelAmountCtrl,
                            keyboardType: TextInputType.number,
                            decoration: const InputDecoration(labelText: 'จำนวนเงิน (บาท)', border: OutlineInputBorder(), suffixText: 'บาท'),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    Row(
                      children: [
                        Expanded(
                          child: TextField(
                            controller: stationCtrl,
                            decoration: const InputDecoration(labelText: 'สถานีบริการน้ำมัน', border: OutlineInputBorder()),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: TextField(
                            controller: receiptCtrl,
                            decoration: const InputDecoration(labelText: 'เลขที่ใบเสร็จ', border: OutlineInputBorder()),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 14),

                    // Certifications
                    CheckboxListTile(
                      dense: true,
                      title: Text('พนักงานขับรถรับรองว่าได้ขับรถไปตามเส้นทางจริง', style: GoogleFonts.sarabun(fontSize: 13)),
                      value: certDriver,
                      activeColor: const Color(0xFF00695C),
                      onChanged: (v) => setModalState(() => certDriver = v ?? false),
                    ),
                    CheckboxListTile(
                      dense: true,
                      title: Text('ผู้ขอใช้รถรับรองความถูกต้องของการเดินทาง', style: GoogleFonts.sarabun(fontSize: 13)),
                      value: certRequester,
                      activeColor: const Color(0xFF00695C),
                      onChanged: (v) => setModalState(() => certRequester = v ?? false),
                    ),
                  ],
                ),
              ),
            ),
            actions: [
              OutlinedButton(
                onPressed: isSaving ? null : () => Navigator.pop(ctx),
                child: Text('ยกเลิก', style: GoogleFonts.sarabun()),
              ),
              ElevatedButton.icon(
                style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFF00695C), foregroundColor: Colors.white),
                onPressed: isSaving
                    ? null
                    : () async {
                        setModalState(() => isSaving = true);
                        await prov.apiService.completeSubmissionTrip(id, {
                          'start_mileage': startMileage,
                          'end_mileage': endVal,
                          'fuel_liters': double.tryParse(fuelLitersCtrl.text) ?? 0.0,
                          'fuel_amount': double.tryParse(fuelAmountCtrl.text) ?? 0.0,
                          'station_name': stationCtrl.text,
                          'receipt_number': receiptCtrl.text,
                          'certified_by_driver': certDriver,
                          'certified_by_requester': certRequester,
                          'notes': notesCtrl.text,
                        });
                        if (mounted) Navigator.pop(ctx);
                        _loadAllData();
                      },
                icon: isSaving ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Icon(Icons.check_circle_rounded),
                label: Text('บันทึกปิดภารกิจ', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
              ),
            ],
          );
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: PreferredSize(
        preferredSize: const Size.fromHeight(56),
        child: Container(
          color: Colors.white,
          child: TabBar(
            controller: _tabController,
            labelColor: const Color(0xFF00695C),
            unselectedLabelColor: Colors.blueGrey.shade600,
            indicatorColor: const Color(0xFF00695C),
            labelStyle: GoogleFonts.sarabun(fontWeight: FontWeight.bold),
            unselectedLabelStyle: GoogleFonts.sarabun(),
            tabs: [
              Tab(icon: const Icon(Icons.rule_rounded, size: 20), text: '1. รายการคำขอ / พยาน / รออนุมัติ (${_submissions.length})'),
              Tab(icon: const Icon(Icons.local_shipping_rounded, size: 20), text: '2. บันทึกไมล์ & น้ำมันเชื้อเพลิง'),
              Tab(icon: const Icon(Icons.directions_car_filled_rounded, size: 20), text: '3. ข้อมูลรถส่วนกลางของศาล (${_vehicles.length})'),
            ],
          ),
        ),
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : _errorMessage != null
              ? Center(child: Text('เกิดข้อผิดพลาด: $_errorMessage', style: GoogleFonts.sarabun()))
              : TabBarView(
                  controller: _tabController,
                  children: [
                    _buildSubmissionsTab(),
                    _buildTripsTab(),
                    _buildVehiclesTab(),
                  ],
                ),
    );
  }

  Widget _buildSubmissionsTab() {
    final filtered = _submissions.where((s) {
      if (_formFilter == 'ALL') return true;
      return (s['form_type_code'] ?? '') == _formFilter;
    }).toList();

    return Column(
      children: [
        Container(
          color: Colors.white,
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 10),
          child: Row(
            children: [
              ChoiceChip(
                label: Text('ทั้งหมด (${_submissions.length})', style: GoogleFonts.sarabun(fontWeight: FontWeight.w600)),
                selected: _formFilter == 'ALL',
                onSelected: (_) => setState(() => _formFilter = 'ALL'),
              ),
              const SizedBox(width: 8),
              ChoiceChip(
                label: Text('บันทึกข้อความลงเวลา', style: GoogleFonts.sarabun(fontWeight: FontWeight.w600)),
                selected: _formFilter == 'ATTENDANCE_MEMO',
                onSelected: (_) => setState(() => _formFilter = 'ATTENDANCE_MEMO'),
              ),
              const SizedBox(width: 8),
              ChoiceChip(
                label: Text('ขอใช้รถส่วนกลาง', style: GoogleFonts.sarabun(fontWeight: FontWeight.w600)),
                selected: _formFilter == 'VEHICLE_REQUEST',
                onSelected: (_) => setState(() => _formFilter = 'VEHICLE_REQUEST'),
              ),
              const Spacer(),
              IconButton(
                tooltip: 'รีเฟรชรายการ',
                onPressed: _loadAllData,
                icon: const Icon(Icons.refresh_rounded),
              ),
            ],
          ),
        ),
        const Divider(height: 1),
        Expanded(
          child: filtered.isEmpty
              ? Center(
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(Icons.inbox_outlined, size: 64, color: Colors.grey.shade400),
                      const SizedBox(height: 12),
                      Text('ยังไม่มีรายการคำขอในหมวดนี้', style: GoogleFonts.sarabun(fontSize: 16, color: Colors.grey.shade600)),
                    ],
                  ),
                )
              : ListView.builder(
                  padding: const EdgeInsets.all(20),
                  itemCount: filtered.length,
                  itemBuilder: (ctx, idx) => _buildSubmissionCard(filtered[idx]),
                ),
        ),
      ],
    );
  }

  int? _printingSubmissionId;

  Future<void> _printSubmissionPdf(int subId, String subNo) async {
    if (_printingSubmissionId != null) return;
    setState(() => _printingSubmissionId = subId);
    try {
      final api = Provider.of<FormProvider>(context, listen: false).apiService;
      final bytes = await api.fetchSubmissionPdfBytes(subId);
      if (bytes.isEmpty) {
        throw Exception('เซิร์ฟเวอร์ส่งคืนไฟล์ PDF ว่างเปล่า');
      }
      await printPdfBytes(bytes, filename: '$subNo.pdf');
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('ไม่สามารถสร้างไฟล์ PDF ได้: $e', style: GoogleFonts.sarabun()),
            backgroundColor: Colors.red.shade700,
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() => _printingSubmissionId = null);
      }
    }
  }

  Widget _buildSubmissionCard(Map<String, dynamic> sub) {
    final status = sub['status'] as String? ?? 'DRAFT';
    final isOutOfJur = sub['is_out_of_jurisdiction'] == true;
    final isVehicle = sub['is_vehicle_form'] == true;
    final reqWitnesses = sub['requires_witnesses'] == true;
    final w1Ok = sub['witness_1_approved'] == true;
    final w2Ok = sub['witness_2_approved'] == true;
    final subId = sub['id'] as int;
    final subNo = (sub['submission_no'] ?? 'permit_$subId').toString();
    final isPrintingThis = _printingSubmissionId == subId;
    final isHighlighted = widget.initialSubmissionId != null && widget.initialSubmissionId == subId;

    return Card(
      margin: const EdgeInsets.only(bottom: 14),
      elevation: isHighlighted ? 4 : 1,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: isHighlighted ? const BorderSide(color: Color(0xFF00695C), width: 2) : BorderSide.none,
      ),
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                _buildStatusBadge(status),
                const SizedBox(width: 8),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: isVehicle ? Colors.blue.shade50 : Colors.teal.shade50,
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text(
                    (sub['form_type_name'] ?? '').toString(),
                    style: GoogleFonts.sarabun(
                      fontSize: 11.5,
                      fontWeight: FontWeight.bold,
                      color: isVehicle ? Colors.blue.shade900 : const Color(0xFF004D40),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                if (isOutOfJur)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    decoration: BoxDecoration(color: Colors.orange.shade50, borderRadius: BorderRadius.circular(6), border: Border.all(color: Colors.orange.shade300)),
                    child: Text('นอกเขตอำนาจศาล (เสนอ ผอ. ถึง หน.ศาล)', style: GoogleFonts.sarabun(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.brown)),
                  ),
                const Spacer(),
                Text(
                  sub['submission_no'] ?? '',
                  style: GoogleFonts.sarabun(fontSize: 14, fontWeight: FontWeight.bold, color: Colors.blueGrey.shade800),
                ),
              ],
            ),
            const Divider(height: 20),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  flex: 3,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'ผู้ขอ: ${sub['requester_name']} (${sub['requester_position']})',
                        style: GoogleFonts.sarabun(fontSize: 15, fontWeight: FontWeight.bold),
                      ),
                      const SizedBox(height: 4),
                      if (isVehicle) ...[
                        Text('สถานที่ไป: ${sub['destination_summary']}', style: GoogleFonts.sarabun(fontSize: 13, color: Colors.blueGrey.shade700)),
                        Text('วัตถุประสงค์: ${sub['purpose_summary']}', style: GoogleFonts.sarabun(fontSize: 13, color: Colors.blueGrey.shade700)),
                      ] else ...[
                        Text('รายละเอียด: ${sub['purpose_summary']}', style: GoogleFonts.sarabun(fontSize: 13.5, color: Colors.blueGrey.shade800)),
                      ],
                    ],
                  ),
                ),
                Expanded(
                  flex: 2,
                  child: isVehicle
                      ? Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('รถที่จัดให้: ${sub['assigned_vehicle_plate'] ?? 'ยังไม่ได้จัดรถ'}', style: GoogleFonts.sarabun(fontSize: 13, fontWeight: FontWeight.bold)),
                            Text('พนักงานขับรถ: ${sub['assigned_driver_name'] ?? 'ยังไม่ได้มอบหมาย'}', style: GoogleFonts.sarabun(fontSize: 13)),
                          ],
                        )
                      : reqWitnesses
                          ? Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Icon(w1Ok ? Icons.check_circle : Icons.hourglass_top, size: 15, color: w1Ok ? Colors.teal : Colors.orange),
                                    const SizedBox(width: 4),
                                    Expanded(
                                      child: Text(
                                        'พยาน 1: ${sub['witness_1_name'] ?? '-'} (${w1Ok ? 'รับทราบแล้ว' : 'รอรับทราบ'})',
                                        style: GoogleFonts.sarabun(fontSize: 12.5, fontWeight: w1Ok ? FontWeight.bold : FontWeight.normal),
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 4),
                                Row(
                                  children: [
                                    Icon(w2Ok ? Icons.check_circle : Icons.hourglass_top, size: 15, color: w2Ok ? Colors.teal : Colors.orange),
                                    const SizedBox(width: 4),
                                    Expanded(
                                      child: Text(
                                        'พยาน 2: ${sub['witness_2_name'] ?? '-'} (${w2Ok ? 'รับทราบแล้ว' : 'รอรับทราบ'})',
                                        style: GoogleFonts.sarabun(fontSize: 12.5, fontWeight: w2Ok ? FontWeight.bold : FontWeight.normal),
                                      ),
                                    ),
                                  ],
                                ),
                              ],
                            )
                          : const SizedBox.shrink(),
                ),
              ],
            ),
            const SizedBox(height: 14),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                OutlinedButton.icon(
                  onPressed: isPrintingThis ? null : () => _printSubmissionPdf(subId, subNo),
                  icon: isPrintingThis
                      ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Icon(Icons.print_rounded, size: 16),
                  label: Text(
                    isPrintingThis ? 'กำลังสร้าง PDF...' : (isVehicle ? 'พิมพ์ใบอนุญาต (PDF)' : 'พิมพ์บันทึกข้อความ (PDF)'),
                    style: GoogleFonts.sarabun(fontWeight: FontWeight.bold),
                  ),
                ),
                const SizedBox(width: 8),
                if (status == 'PENDING_WITNESSES')
                  ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(backgroundColor: Colors.deepOrange.shade700, foregroundColor: Colors.white),
                    onPressed: () => _openWitnessAcknowledgeModal(sub),
                    icon: const Icon(Icons.how_to_reg_rounded, size: 16),
                    label: Text('ยืนยันรับทราบ (พยาน)', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                  ),
                if (status == 'PENDING_DIRECTOR')
                  ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFF00695C), foregroundColor: Colors.white),
                    onPressed: () => _openApprovalModal(sub, true),
                    icon: const Icon(Icons.assignment_turned_in_rounded, size: 16),
                    label: Text('ผอ. พิจารณา/สั่งการ', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                  ),
                if (status == 'PENDING_CHIEF')
                  ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(backgroundColor: Colors.indigo.shade800, foregroundColor: Colors.white),
                    onPressed: () => _openApprovalModal(sub, false),
                    icon: const Icon(Icons.gavel_rounded, size: 16),
                    label: Text('หัวหน้าศาล สั่งการ', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                  ),
                if (status == 'APPROVED' && isVehicle)
                  ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(backgroundColor: Colors.amber.shade800, foregroundColor: Colors.white),
                    onPressed: () => _openCompleteTripModal(sub),
                    icon: const Icon(Icons.speed_rounded, size: 16),
                    label: Text('บันทึกขากลับ (ไมล์/น้ำมัน)', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildTripsTab() {
    final approvedOrCompleted = _submissions.where((s) => s['status'] == 'APPROVED' || s['status'] == 'COMPLETED').toList();

    if (approvedOrCompleted.isEmpty) {
      return Center(
        child: Text('ไม่มีรายการที่อนุมัติแล้วที่ต้องบันทึกไมล์', style: GoogleFonts.sarabun(fontSize: 16, color: Colors.grey.shade600)),
      );
    }

    return ListView.builder(
      padding: const EdgeInsets.all(20),
      itemCount: approvedOrCompleted.length,
      itemBuilder: (ctx, idx) {
        final sub = approvedOrCompleted[idx];
        final isCompleted = sub['status'] == 'COMPLETED';

        return Card(
          margin: const EdgeInsets.only(bottom: 12),
          child: ListTile(
            leading: Icon(
              isCompleted ? Icons.check_circle_rounded : Icons.pending_actions_rounded,
              color: isCompleted ? Colors.teal : Colors.amber.shade800,
              size: 32,
            ),
            title: Text('${sub['submission_no']} - ${sub['assigned_vehicle_plate'] ?? 'รถส่วนกลาง'}', style: GoogleFonts.sarabun(fontWeight: FontWeight.bold)),
            subtitle: Text('ผู้ขอ: ${sub['requester_name']} | เส้นทาง: ${sub['destination_summary']}', style: GoogleFonts.sarabun()),
            trailing: isCompleted
                ? Chip(label: Text('เสร็จสิ้นภารกิจ', style: GoogleFonts.sarabun(fontSize: 12, color: Colors.white)), backgroundColor: Colors.teal)
                : ElevatedButton.icon(
                    onPressed: () => _openCompleteTripModal(sub),
                    icon: const Icon(Icons.edit_note_rounded, size: 16),
                    label: Text('บันทึกไมล์ขากลับ', style: GoogleFonts.sarabun()),
                  ),
          ),
        );
      },
    );
  }

  Widget _buildVehiclesTab() {
    return ListView.builder(
      padding: const EdgeInsets.all(20),
      itemCount: _vehicles.length,
      itemBuilder: (ctx, idx) {
        final v = _vehicles[idx];
        return Card(
          margin: const EdgeInsets.only(bottom: 12),
          child: Padding(
            padding: const EdgeInsets.all(16.0),
            child: Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(color: Colors.teal.shade50, borderRadius: BorderRadius.circular(10)),
                  child: const Icon(Icons.directions_car_rounded, color: Color(0xFF00695C), size: 28),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(v['license_plate'] ?? '', style: GoogleFonts.sarabun(fontSize: 16, fontWeight: FontWeight.bold)),
                      Text('${v['brand']} ${v['model']} (${v['color']}) - ประเภท: ${v['vehicle_type_name']}', style: GoogleFonts.sarabun(color: Colors.blueGrey.shade700)),
                      Text('เชื้อเพลิง: ${v['fuel_type']}', style: GoogleFonts.sarabun(fontSize: 12, color: Colors.blueGrey.shade500)),
                    ],
                  ),
                ),
                Column(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Text('เลขไมล์ปัจจุบัน', style: GoogleFonts.sarabun(fontSize: 11, color: Colors.blueGrey.shade600)),
                    Text('${NumberFormat("#,##0").format(v['current_mileage'] ?? 0)} กม.', style: GoogleFonts.sarabun(fontSize: 16, fontWeight: FontWeight.bold, color: Colors.teal.shade900)),
                  ],
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildStatusBadge(String status) {
    Color bg = Colors.grey.shade100;
    Color fg = Colors.grey.shade800;
    String label = status;

    switch (status) {
      case 'PENDING_WITNESSES':
        bg = Colors.deepOrange.shade50;
        fg = Colors.deepOrange.shade900;
        label = 'รอพยานรับทราบ (2 คน)';
        break;
      case 'PENDING_DIRECTOR':
        bg = Colors.amber.shade100;
        fg = Colors.brown.shade900;
        label = 'รอ ผอ. อนุมัติ/พิจารณา';
        break;
      case 'PENDING_CHIEF':
        bg = Colors.indigo.shade100;
        fg = Colors.indigo.shade900;
        label = 'เสนอ ผอ. แล้ว รอหัวหน้าศาลสั่งการ';
        break;
      case 'APPROVED':
        bg = Colors.teal.shade100;
        fg = Colors.teal.shade900;
        label = 'อนุมัติเรียบร้อย';
        break;
      case 'COMPLETED':
        bg = Colors.blue.shade100;
        fg = Colors.blue.shade900;
        label = 'เสร็จสิ้นภารกิจ (บันทึกไมล์แล้ว)';
        break;
      case 'REJECTED':
        bg = Colors.red.shade100;
        fg = Colors.red.shade900;
        label = 'ไม่อนุมัติ';
        break;
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(6)),
      child: Text(label, style: GoogleFonts.sarabun(fontSize: 12, fontWeight: FontWeight.bold, color: fg)),
    );
  }
}
