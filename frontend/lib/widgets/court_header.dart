import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../providers/form_provider.dart';

class CourtHeader extends StatelessWidget implements PreferredSizeWidget {
  const CourtHeader({super.key});

  @override
  Size get preferredSize => const Size.fromHeight(68);

  @override
  Widget build(BuildContext context) {
    final prov = Provider.of<FormProvider>(context);
    final isCompact = MediaQuery.of(context).size.width < 900;

    return Container(
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          colors: [Color(0xFF004D40), Color(0xFF00695C), Color(0xFF0D47A1)],
          begin: Alignment.centerLeft,
          end: Alignment.centerRight,
        ),
        boxShadow: [
          BoxShadow(color: Colors.black26, offset: Offset(0, 2), blurRadius: 6),
        ],
      ),
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 10),
      child: SafeArea(
        child: Row(
          children: [
            Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(
                color: Colors.white.withValues(alpha: 0.16),
                shape: BoxShape.circle,
                border: Border.all(color: Colors.white30, width: 1.5),
              ),
              child: const Center(
                child: Icon(Icons.print_rounded, color: Colors.white, size: 24),
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Text(
                        prov.courtName,
                        style: GoogleFonts.sarabun(
                          fontSize: isCompact ? 15 : 17,
                          fontWeight: FontWeight.bold,
                          color: Colors.white,
                        ),
                      ),
                      if (!isCompact) ...[
                        const SizedBox(width: 8),
                        Text(
                          '(Court Smart Form & Print Studio)',
                          style: GoogleFonts.sarabun(
                            fontSize: 12,
                            color: Colors.teal.shade100,
                          ),
                        ),
                      ],
                    ],
                  ),
                  const SizedBox(height: 2),
                  Row(
                    children: [
                      Text(
                        'ระบบออกแบบและจัดพิมพ์แบบฟอร์มอัจฉริยะ (A4 / A5 / ซองจดหมาย / สมุดเช็ค)',
                        style: GoogleFonts.sarabun(
                          fontSize: isCompact ? 11.5 : 12.5,
                          color: Colors.teal.shade50,
                        ),
                      ),
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                        decoration: BoxDecoration(
                          color: prov.isLiteMode
                              ? Colors.deepOrange.shade600
                              : (prov.isFormAdmin ? Colors.amber.shade700 : Colors.lightBlue.shade600),
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Text(
                          prov.isLiteMode
                              ? 'โหมด: LITE / STANDALONE (พิมพ์อิสระ ไม่ต้องล็อกอิน)'
                              : (prov.isFormAdmin
                                  ? 'สิทธิ์: ADMIN (ผู้ดูแลแม่แบบ)'
                                  : 'สิทธิ์: ผู้ใช้งานทั่วไป'),
                          style: GoogleFonts.sarabun(
                            fontSize: 10,
                            fontWeight: FontWeight.bold,
                            color: Colors.white,
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            if (prov.canSwitchRole)
              Padding(
                padding: const EdgeInsets.only(right: 10),
                child: InkWell(
                  borderRadius: BorderRadius.circular(20),
                  onTap: () {
                    final next = !prov.isSimulatingUser;
                    prov.setSimulateUser(next);
                    ScaffoldMessenger.of(context).showSnackBar(
                      SnackBar(
                        content: Text(
                          next
                              ? 'สลับเป็นมุมมองผู้ใช้งานทั่วไป (User) สำหรับทดสอบระบบแล้ว'
                              : 'สลับกลับเป็นสิทธิ์ผู้ดูแลแม่แบบ (Admin) แล้ว',
                          style: GoogleFonts.sarabun(),
                        ),
                        backgroundColor: next ? Colors.deepOrange.shade700 : const Color(0xFF004D40),
                        duration: const Duration(seconds: 2),
                      ),
                    );
                  },
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                    decoration: BoxDecoration(
                      color: prov.isSimulatingUser ? Colors.deepOrange.shade600 : Colors.white.withValues(alpha: 0.16),
                      borderRadius: BorderRadius.circular(20),
                      border: Border.all(
                        color: prov.isSimulatingUser ? Colors.amber.shade200 : Colors.white30,
                      ),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(prov.isSimulatingUser ? Icons.visibility : Icons.swap_horiz, size: 15, color: Colors.white),
                        const SizedBox(width: 4),
                        Text(
                          prov.isSimulatingUser ? 'มุมมอง: User (สลับกลับ)' : 'สลับมุมมอง User',
                          style: GoogleFonts.sarabun(fontSize: 11.5, fontWeight: FontWeight.bold, color: Colors.white),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            if (prov.isAuthenticated && !prov.isLiteMode && !isCompact)
              InkWell(
                borderRadius: BorderRadius.circular(20),
                onTap: () => _showReadOnlyProfileDialog(context, prov),
                child: Container(
                  margin: const EdgeInsets.only(right: 12),
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(20),
                    border: Border.all(color: Colors.white24),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const CircleAvatar(
                        radius: 13,
                        backgroundColor: Colors.white24,
                        child: Icon(Icons.person, size: 16, color: Colors.white),
                      ),
                      const SizedBox(width: 8),
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(
                            prov.displayName,
                            style: GoogleFonts.sarabun(
                              fontSize: 12.5,
                              fontWeight: FontWeight.bold,
                              color: Colors.white,
                            ),
                          ),
                          Text(
                            '${prov.position} • ${prov.department}',
                            style: GoogleFonts.sarabun(
                              fontSize: 10.5,
                              color: Colors.teal.shade100,
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            if (!prov.isLiteMode)
              ElevatedButton.icon(
                onPressed: prov.logoutToPortal,
                icon: const Icon(Icons.apps_rounded, size: 17),
                label: Text(
                  isCompact ? 'Portal' : 'กลับสู่ระบบหลัก (Portal)',
                  style: GoogleFonts.sarabun(fontWeight: FontWeight.bold, fontSize: 12.5),
                ),
                style: ElevatedButton.styleFrom(
                  backgroundColor: Colors.white,
                  foregroundColor: const Color(0xFF004D40),
                  elevation: 0,
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
                ),
              )
            else
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: Colors.white30),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(Icons.offline_bolt_rounded, color: Colors.amberAccent, size: 16),
                    const SizedBox(width: 6),
                    Text(
                      'Standalone Mode (--lite)',
                      style: GoogleFonts.sarabun(
                        fontWeight: FontWeight.bold,
                        fontSize: 12,
                        color: Colors.white,
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }

  void _showReadOnlyProfileDialog(BuildContext context, FormProvider prov) {
    final user = prov.user ?? {};
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: Row(
          children: [
            const Icon(Icons.badge_outlined, color: Color(0xFF004D40)),
            const SizedBox(width: 8),
            Text('ข้อมูลผู้ใช้งาน (ดูอย่างเดียว)', style: GoogleFonts.sarabun(fontSize: 17, fontWeight: FontWeight.bold)),
          ],
        ),
        content: SizedBox(
          width: 400,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                margin: const EdgeInsets.only(bottom: 12),
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: Colors.amber.shade50,
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: Colors.amber.shade300),
                ),
                child: Row(
                  children: [
                    Icon(Icons.lock_outline, size: 18, color: Colors.amber.shade900),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'ข้อมูลผู้ใช้งานถูกกำหนดโดยผู้ดูแลระบบสูงสุด (Admin ใหญ่) ไม่สามารถแก้ไขได้ ท่านสามารถเปลี่ยนรหัสผ่านได้ที่หน้า Central Portal',
                        style: GoogleFonts.sarabun(fontSize: 12, color: Colors.amber.shade900),
                      ),
                    ),
                  ],
                ),
              ),
              TextField(
                controller: TextEditingController(text: prov.displayName),
                readOnly: true,
                decoration: InputDecoration(labelText: 'ชื่อ - นามสกุล', border: const OutlineInputBorder(), isDense: true, filled: true, fillColor: Colors.grey.shade100),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: TextEditingController(text: prov.position),
                readOnly: true,
                decoration: InputDecoration(labelText: 'ตำแหน่ง', border: const OutlineInputBorder(), isDense: true, filled: true, fillColor: Colors.grey.shade100),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: TextEditingController(text: prov.department),
                readOnly: true,
                decoration: InputDecoration(labelText: 'หน่วยงาน / แผนก', border: const OutlineInputBorder(), isDense: true, filled: true, fillColor: Colors.grey.shade100),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: TextEditingController(text: (user['username'] ?? '-').toString()),
                readOnly: true,
                decoration: InputDecoration(labelText: 'ชื่อผู้ใช้งาน (Username)', border: const OutlineInputBorder(), isDense: true, filled: true, fillColor: Colors.grey.shade100),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: Text('ปิดหน้าต่าง', style: GoogleFonts.sarabun())),
        ],
      ),
    );
  }
}
