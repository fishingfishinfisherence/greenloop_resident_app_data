"""Local USB bridge for the Green Loop SQLite review workflow (standard library only)."""
import argparse
from contextlib import closing
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import re
import secrets
import sqlite3

from src import app_services as rewards
from src.db import init_db, open_db


MATERIALS = {"Paper", "Plastics", "Metals", "Glass Bottles"}


def resident(conn, user_id):
    row = conn.execute("SELECT * FROM users WHERE id = ? AND role = 'resident'", (user_id,)).fetchone()
    if not row or not row['community_id']:
        raise ValueError('Select a resident with an assigned community.')
    return row


def account(conn, user_id, binding):
    user = resident(conn, user_id)
    history = conn.execute(
        """SELECT s.id, s.status, s.submitted_at, s.rejected_reason,
                  COALESCE((SELECT SUM(delta_points) FROM points_ledger p
                            WHERE p.related_submission_id = s.id), 0) AS awarded
           FROM recycling_submissions s WHERE s.user_id = ?
           ORDER BY s.submitted_at DESC, s.id DESC LIMIT 20""", (user_id,))
    return dict(binding=binding, name=user['display_name'], points=rewards.get_user_balance(conn, user_id),
                drops=rewards.get_user_drops_balance(conn, user_id), tokens=rewards.get_user_harvest_token_balance(conn, user_id),
                history=[dict(row) for row in history])


def record(conn, user_id, binding, body):
    if not isinstance(body, dict) or set(body) != {'binding', 'request_id', 'material', 'kg', 'count'}:
        raise ValueError('Invalid submission fields.')
    if body['binding'] != binding or not re.fullmatch('[0-9a-f]{32}', str(body['request_id'])):
        raise ValueError('Invalid account or receipt.')
    material, kg, count = body['material'], body['kg'], body['count']
    if not isinstance(material, str) or material not in MATERIALS:
        raise ValueError('Unknown material.')
    if type(kg) not in (float, int) or not 0 <= kg <= 10000 or not math.isfinite(kg):
        raise ValueError('Invalid weight.')
    if type(count) is not int or not 0 <= count <= 10000 or (kg > 0) == (count > 0):
        raise ValueError('Enter one positive weight or count.')
    receipt = body['request_id']
    with rewards.write_transaction(conn):
        user = resident(conn, user_id)
        old = conn.execute('SELECT * FROM mobile_receipts WHERE user_id=? AND request_id=?', (user_id, receipt)).fetchone()
        if old:
            if (old['material'], old['kg'], old['count']) != (material, kg, count):
                raise ValueError('This receipt is already assigned to another submission.')
            return old['submission_id']
        sub = rewards.create_pending_submission(conn, user_id=user_id, community_id=user['community_id'],
                                                 items=[rewards.WasteLineInput(material, kg, count)])
        conn.execute('INSERT INTO mobile_receipts VALUES (?, ?, ?, ?, ?, ?)', (user_id, receipt, material, kg, count, sub))
        return sub


def make_server(path, user_id, token, port=8765):
    with closing(open_db(path)) as conn, conn:
        resident(conn, user_id)
        conn.execute('''CREATE TABLE IF NOT EXISTS mobile_receipts (
            user_id TEXT NOT NULL, request_id TEXT NOT NULL, material TEXT NOT NULL, kg REAL NOT NULL,
            count INTEGER NOT NULL, submission_id TEXT NOT NULL UNIQUE REFERENCES recycling_submissions(id),
            PRIMARY KEY(user_id, request_id))''')
        conn.execute('CREATE TABLE IF NOT EXISTS mobile_instance (id INTEGER PRIMARY KEY CHECK(id=1), nonce TEXT NOT NULL)')
        conn.execute('INSERT OR IGNORE INTO mobile_instance VALUES (1, ?)', (secrets.token_hex(16),))
        nonce = conn.execute('SELECT nonce FROM mobile_instance WHERE id=1').fetchone()[0]
    binding = hashlib.sha256(f'{nonce}:{user_id}'.encode()).hexdigest()

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(10)

        def reply(self, code, value):
            data = json.dumps(value, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def handle_api(self):
            supplied = self.headers.get('Authorization', '').encode()
            if not hmac.compare_digest(supplied, f'Bearer {token}'.encode()):
                return self.reply(401, {'error': '配对码无效，请重新连接。'})
            try:
                with closing(open_db(path)) as conn:
                    if self.command == 'GET' and self.path == '/account':
                        conn.execute('BEGIN')
                        return self.reply(200, account(conn, user_id, binding))
                    if self.command == 'POST' and self.path == '/submissions':
                        size = int(self.headers.get('Content-Length', '0'))
                        if not 0 < size <= 4096:
                            return self.reply(400, {'error': 'Invalid content length.'})
                        result = record(conn, user_id, binding, json.loads(self.rfile.read(size)))
                        return self.reply(200, {'id': result})
                    self.reply(404, {'error': 'Unknown route.'})
            except (ValueError, UnicodeError) as exc:
                self.reply(400, {'error': str(exc)})
            except sqlite3.Error:
                self.reply(503, {'error': '数据库暂时不可用，请用原收据重试。'})

        do_GET = do_POST = handle_api

    return ThreadingHTTPServer(('127.0.0.1', port), Handler)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--db', type=Path, required=True)
    sub = ap.add_subparsers(dest='action', required=True)
    sub.add_parser('init', help='Initialize a new demo database')
    serve = sub.add_parser('serve', help='Pair one resident on localhost:8765')
    serve.add_argument('--resident', default='u_resident_1')
    review = sub.add_parser('review', help='Local community review; lists pending receipts by default')
    review.add_argument('--reviewer', default='u_admin_1')
    decision = review.add_mutually_exclusive_group()
    decision.add_argument('--approve', metavar='SUBMISSION')
    decision.add_argument('--reject', metavar='SUBMISSION')
    review.add_argument('--reason', default='社区审核未通过')
    args = ap.parse_args()
    if args.action == 'init':
        args.db.parent.mkdir(parents=True, exist_ok=True)
        args.db.touch(exist_ok=False)
        init_db(args.db)
        return
    if not args.db.is_file():
        ap.error('Choose an existing database or use init first.')
    if args.action == 'serve':
        token = secrets.token_urlsafe(18)
        with make_server(args.db, args.resident, token) as server:
            print(f'USB 配对码（{args.resident}）：{token}', flush=True)
            server.serve_forever()
        return
    with closing(open_db(args.db)) as conn, rewards.write_transaction(conn):
        admin = conn.execute("SELECT community_id FROM users WHERE id=? AND role='community_admin'", (args.reviewer,)).fetchone()
        if not admin:
            ap.error('Select a community administrator.')
        target = args.approve or args.reject
        if not target:
            for row in conn.execute('''SELECT s.id, s.user_id, i.waste_type, i.kg, i.count FROM recycling_submissions s
                                       JOIN recycling_submission_items i ON i.submission_id=s.id
                                       WHERE s.community_id=? AND s.status=? ORDER BY s.submitted_at''',
                                    (admin[0], rewards.STATUSES.SUBMISSION_PENDING)):
                print(*row, sep='\t')
            return
        if not conn.execute('SELECT 1 FROM recycling_submissions WHERE id=? AND community_id=?', (target, admin[0])).fetchone():
            ap.error('Submission is outside this community or does not exist.')
        if args.approve:
            changed = rewards.verify_submission(conn, submission_id=target, verified_by=args.reviewer)
        else:
            changed = rewards.reject_submission(conn, submission_id=target, verified_by=args.reviewer, reason=args.reason)
        print('审核已记录。' if changed else '该登记已有审核结果。')


if __name__ == '__main__':
    main()
