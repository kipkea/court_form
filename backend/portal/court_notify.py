"""
court_notify.py — ไลบรารีกลางสำหรับให้ระบบงานย่อยทุกตัว (court_ot, court_GDMS, court_patsadu, court_budget ฯลฯ)
ส่งข้อความแจ้งเตือนและปุ่ม Deep-Link Action เข้าสู่ระบบสื่อสารภายในองค์กร (Court Mailbox บน court_portal)

ออกแบบให้ทำงานแบบ Non-Blocking / Fail-Safe:
- หากเรียกจากภายในระบบเดียวกับ court_portal หรือใช้ฐานข้อมูล cdmc_system เดียวกัน จะสามารถส่งผ่าน HTTP API
  หรือบันทึกลงตาราง messaging_* โดยตรงได้ทันที
- หากเกิดข้อผิดพลาดในการเชื่อมต่อ ระบบงานต้นทางจะไม่พังตาม (Fail-Safe)
"""
import json
import uuid
import urllib.request
import urllib.error
from datetime import datetime
from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone


DEFAULT_PORTAL_URL = getattr(settings, 'PORTAL_INTERNAL_BASE_URL', 'http://localhost:8888').rstrip('/')
PORTAL_SECRET_KEY = getattr(settings, 'PORTAL_SECRET_KEY', 'portal-sso-shared-secret-key-cdmc-2026')


def send_portal_notification(
    *,
    app_code: str,
    app_name: str = '',
    subject: str,
    body_text: str,
    user_ids: list[int] | None = None,
    usernames: list[str] | None = None,
    app_roles: list[dict] | None = None,
    court_id: int | None = None,
    priority: str = 'HIGH',
    category: str = '',
    ref_key: str = '',
    dedupe_key: str = '',
    actions: list[dict] | None = None,
    body_rich: dict | None = None,
) -> dict:
    """
    ส่งข้อความแจ้งเตือนจากระบบงานเข้าสู่ Court Mailbox
    ตัวอย่างการใช้งาน:
        send_portal_notification(
            app_code='court_ot',
            app_name='ระบบจัดเวรปฏิบัติงานนอกเวลาราชการ (Court OT)',
            subject='นาย A ขอเปลี่ยนเวรจับค้นกับท่าน',
            body_text='เวรวันที่ 15 พ.ย. 2569 ขอสลับกับเวรของท่านในวันที่ 20 พ.ย. 2569',
            user_ids=[target_user_id],
            priority='HIGH',
            category='ot.swap_request',
            ref_key=f'swap:{swap.id}',
            dedupe_key=f'ot-swap-{swap.id}-pending-b',
            actions=[
                {
                    'label': 'คลิกเพื่อตอบรับ / ปฏิเสธคำขอเปลี่ยนเวร',
                    'style': 'primary',
                    'icon': 'swap_horiz',
                    'app_code': 'court_ot',
                    'next_path': f'/?tab=swaps&swap_id={swap.id}',
                }
            ],
        )
    """
    payload = {
        'app_code': app_code,
        'app_name': app_name or app_code,
        'subject': subject,
        'body_text': body_text,
        'body_rich': body_rich or {
            'blocks': [{'text': body_text, 'bold': False, 'size': 16, 'color': '#1E293B'}]
        },
        'priority': priority,
        'category': category or f'{app_code}.notification',
        'court_id': court_id,
        'recipients': {
            'user_ids': list(user_ids or []),
            'usernames': list(usernames or []),
            'app_roles': list(app_roles or []),
        },
        'ref': {
            'app': app_code,
            'key': ref_key,
        },
        'dedupe_key': dedupe_key,
        'actions': actions or [],
    }

    # 1. Fast path: Direct PostgreSQL insert into shared cdmc_system database (< 2ms, zero HTTP timeout lag)
    try:
        return _direct_db_insert_notification(payload)
    except Exception:
        pass

    # 2. Fallback: HTTP API to court_portal
    try:
        req = urllib.request.Request(
            f"{DEFAULT_PORTAL_URL}/api/portal/messaging/system/send/",
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'X-App-Key': PORTAL_SECRET_KEY,
            },
            method='POST',
        )
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except Exception as exc:
        return {'status': 'error', 'error': str(exc)}


def resolve_portal_notification(*, app_code: str, ref_key: str, resolved_by_text: str = 'ดำเนินการเรียบร้อยแล้ว') -> dict:
    """
    แจ้งปิดสถานะปุ่ม Action ในข้อความเมื่อผู้ใช้ดำเนินการในระบบปลายทางเสร็จแล้ว
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                UPDATE messaging_message
                SET is_resolved = TRUE, resolved_at = %s, resolved_by_text = %s, updated_at = %s
                WHERE ref_app = %s AND ref_key = %s AND is_resolved = FALSE
            """, [timezone.now(), resolved_by_text, timezone.now(), app_code, ref_key])
        return {'status': 'resolved_direct'}
    except Exception:
        pass

    payload = {
        'app_code': app_code,
        'ref_app': app_code,
        'ref_key': ref_key,
        'resolved_by_text': resolved_by_text,
    }
    try:
        req = urllib.request.Request(
            f"{DEFAULT_PORTAL_URL}/api/portal/messaging/system/resolve/",
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'X-App-Key': PORTAL_SECRET_KEY,
            },
            method='POST',
        )
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except Exception as exc:
        return {'status': 'error', 'error': str(exc)}


def _direct_db_insert_notification(payload: dict) -> dict:
    now = timezone.now()
    app_code = payload['app_code']
    app_name = payload.get('app_name') or app_code
    dedupe_key = payload.get('dedupe_key') or ''

    with transaction.atomic(), connection.cursor() as cursor:
        if dedupe_key:
            cursor.execute("SELECT id FROM messaging_message WHERE dedupe_key = %s LIMIT 1", [dedupe_key])
            row = cursor.fetchone()
            if row:
                return {'status': 'deduped', 'message_id': row[0]}

        cursor.execute("SELECT id FROM messaging_integrationclient WHERE code = %s LIMIT 1", [app_code])
        c_row = cursor.fetchone()
        if c_row:
            client_id = c_row[0]
        else:
            cursor.execute("""
                INSERT INTO messaging_integrationclient
                (code, name, icon, color, api_key_hash, api_key_prefix, allowed_categories, rate_limit_per_minute, is_active, created_at, updated_at)
                VALUES (%s, %s, %s, %s, '', '', '[]'::jsonb, 300, TRUE, %s, %s)
                RETURNING id
            """, [app_code, app_name, 'notifications_active', '#1565C0', now, now])
            client_id = cursor.fetchone()[0]

        rec_spec = payload.get('recipients') or {}
        user_ids = set(rec_spec.get('user_ids') or [])
        usernames = rec_spec.get('usernames') or []
        if usernames:
            cursor.execute(
                "SELECT id FROM budget_user WHERE username = ANY(%s) AND is_active = TRUE",
                [list(usernames)]
            )
            for (uid,) in cursor.fetchall():
                user_ids.add(uid)

        if not user_ids:
            return {'status': 'no_recipients', 'sent_count': 0}

        cursor.execute("""
            INSERT INTO messaging_message
            (sender_type, sender_app_id, sender_custom_name, court_id, subject,
             body_rich, body_html, body_text, priority, category, allow_reply,
             thread_id, forward_note, ref_app, ref_key, dedupe_key,
             is_resolved, resolved_by_text, is_draft, is_cross_court, created_at, updated_at)
            VALUES
            ('SYSTEM', %s, %s, %s, %s, %s::jsonb, '', %s, %s, %s, FALSE,
             %s, '', %s, %s, %s, FALSE, '', FALSE, FALSE, %s, %s)
            RETURNING id
        """, [
            client_id,
            app_name,
            payload.get('court_id'),
            payload['subject'],
            json.dumps(payload.get('body_rich') or {}),
            payload['body_text'],
            payload.get('priority') or 'HIGH',
            payload.get('category') or f'{app_code}.notification',
            uuid.uuid4().hex,
            payload['ref']['app'],
            payload['ref']['key'],
            dedupe_key,
            now,
            now,
        ])
        msg_id = cursor.fetchone()[0]

        for uid in user_ids:
            cursor.execute("""
                INSERT INTO messaging_messagerecipient
                (message_id, user_id, kind, via_group_name, is_read, is_acknowledged,
                 is_starred, is_archived, is_deleted, created_at)
                VALUES (%s, %s, 'TO', '', FALSE, FALSE, FALSE, FALSE, FALSE, %s)
                ON CONFLICT (message_id, user_id) DO NOTHING
            """, [msg_id, int(uid), now])

        for idx, act in enumerate(payload.get('actions') or []):
            cursor.execute("""
                INSERT INTO messaging_messageaction
                (message_id, label, icon, style, app_code, next_path, action_params, sort_order)
                VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s)
            """, [
                msg_id,
                act.get('label') or 'เปิดดูรายละเอียด',
                act.get('icon') or 'open_in_new',
                act.get('style') or 'primary',
                act.get('app_code') or app_code,
                act.get('next_path') or act.get('path') or '/',
                json.dumps(act.get('action_params') or {}),
                idx,
            ])

    return {'status': 'sent_direct', 'message_id': msg_id, 'recipients_count': len(user_ids)}
