from html import escape
import re
from flask import Blueprint, Response, jsonify, request
from backend.db import get_db

bp = Blueprint("statement", __name__)


def _clean_account_no(value) -> str:
    return re.sub(r"\D", "", str(value or "")).strip()


@bp.get("/statement")
def get_statement():
    account_no = _clean_account_no(request.args.get("account_no"))
    if not account_no:
        return jsonify({"status": "error", "message": "Account number is required"}), 400

    db = get_db()
    acc = db.execute(
        """
        SELECT id, account_number, holder_name, type, ifsc_code, branch_name, balance_paise
        FROM accounts
        WHERE account_number = ?
        """,
        (account_no,),
    ).fetchone()

    if not acc:
        return jsonify({"status": "error", "message": "Account not found"}), 404

    tx_rows = db.execute(
        """
        SELECT txn_date AS date, description AS desc, txn_type, amount_paise
        FROM transactions
        WHERE account_id = ?
        ORDER BY id DESC
        LIMIT 5
        """,
        (acc["id"],),
    ).fetchall()

    return jsonify({
        "status": "ok",
        "account": acc["account_number"],
        "holder_name": acc["holder_name"],
        "account_type": acc["type"],
        "ifsc_code": acc["ifsc_code"],
        "branch_name": acc["branch_name"],
        "balance": round((acc["balance_paise"] or 0) / 100, 2),
        "transactions": [
            {
                "date": r["date"],
                "desc": r["desc"],
                "type": "CR" if r["txn_type"] == "CREDIT" else "DR",
                "amount": round((r["amount_paise"] or 0) / 100, 2),
            }
            for r in tx_rows
        ],
    })


@bp.post("/statement/print")
def print_statement():
    payload = request.get_json(silent=True) or {}
    account_no = _clean_account_no(payload.get("account_no"))
    if not account_no:
        return jsonify({"status": "error", "message": "Account number is required"}), 400

    db = get_db()
    acc = db.execute("SELECT id FROM accounts WHERE account_number = ?", (account_no,)).fetchone()
    if not acc:
        return jsonify({"status": "error", "message": "Account not found"}), 404

    db.execute(
        "INSERT INTO print_jobs (account_id, job_type, status) VALUES (?, 'statement', 'completed')",
        (acc["id"],),
    )
    db.commit()
    return jsonify({"status": "ok"})


@bp.post("/statement/receipt")
def download_statement_receipt():
    payload = request.get_json(silent=True) or {}
    account_no = _clean_account_no(payload.get("account_no"))
    if not account_no:
        return jsonify({"status": "error", "message": "Account number is required"}), 400

    db = get_db()
    acc = db.execute(
        """
        SELECT id, account_number, holder_name, type, ifsc_code, branch_name, balance_paise
        FROM accounts
        WHERE account_number = ?
        """,
        (account_no,),
    ).fetchone()

    if not acc:
        return jsonify({"status": "error", "message": "Account not found"}), 404

    tx_rows = db.execute(
        """
        SELECT txn_date, description, txn_type, amount_paise
        FROM transactions
        WHERE account_id = ?
        ORDER BY id DESC
        LIMIT 5
        """,
        (acc["id"],),
    ).fetchall()

    balance_fmt = f"₹{(acc['balance_paise'] or 0) / 100:,.2f}"
    txn_items_html = "".join(
        f"""
        <div class="rx-item">
          <div class="rx-top">
            <span>{escape(str(r['txn_date']))}</span>
            <span class="rx-amt">{'+' if r['txn_type'] == 'CREDIT' else '-'} ₹{(r['amount_paise'] or 0) / 100:,.2f}</span>
          </div>
          <div class="rx-desc">{escape(str(r['description']))} ({'CR' if r['txn_type'] == 'CREDIT' else 'DR'})</div>
        </div>
        """
        for r in tx_rows
    ) or '<div class="rx-empty">No recent transactions.</div>'

    receipt_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Mini Statement Receipt - {escape(acc['account_number'])}</title>
<style>
  body {{
    font-family: "Courier New", Courier, monospace;
    background: #eef1f5;
    color: #18181b;
    margin: 0;
    padding: 28px 16px;
  }}
  .receipt {{
    max-width: 420px;
    margin: 0 auto;
    background: #ffffff;
    border: 1px solid #d4d4d8;
    padding: 22px 20px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
  }}
  .rx-center {{
    text-align: center;
  }}
  .rx-title {{
    margin: 0;
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 0.06em;
  }}
  .rx-sub {{
    margin: 4px 0 0;
    font-size: 12px;
    color: #52525b;
  }}
  .rx-rule {{
    border: 0;
    border-top: 1px dashed #71717a;
    margin: 14px 0;
  }}
  .rx-line {{
    display: flex;
    justify-content: space-between;
    gap: 12px;
    font-size: 12.5px;
    margin: 5px 0;
  }}
  .rx-line span:last-child {{
    text-align: right;
    font-weight: 700;
  }}
  .rx-sec {{
    font-size: 12px;
    font-weight: 700;
    text-transform: uppercase;
    margin-bottom: 8px;
  }}
  .rx-item {{
    margin-bottom: 9px;
    padding-bottom: 7px;
    border-bottom: 1px dotted #d4d4d8;
    font-size: 12px;
  }}
  .rx-item:last-child {{
    border-bottom: 0;
    margin-bottom: 0;
    padding-bottom: 0;
  }}
  .rx-top {{
    display: flex;
    justify-content: space-between;
    gap: 8px;
    font-weight: 700;
  }}
  .rx-desc {{
    color: #3f3f46;
    margin-top: 2px;
    word-break: break-word;
  }}
  .rx-bal {{
    display: flex;
    justify-content: space-between;
    font-size: 14px;
    font-weight: 700;
    margin: 8px 0;
  }}
  .rx-foot {{
    text-align: center;
    font-size: 11.5px;
    color: #52525b;
    margin-top: 6px;
  }}
  @media print {{
    body {{ background: #fff; padding: 0; }}
    .receipt {{ box-shadow: none; border: none; max-width: 100%; }}
  }}
</style>
</head>
<body>
  <div class="receipt">
    <div class="rx-center">
      <p class="rx-title">SMART BANK KIOSK</p>
      <p class="rx-sub">MINI STATEMENT RECEIPT</p>
      <p class="rx-sub">{escape(acc['branch_name'])} · IFSC: {escape(acc['ifsc_code'])}</p>
    </div>
    <hr class="rx-rule" />
    <div class="rx-line"><span>Account Holder</span><span>{escape(acc['holder_name'])}</span></div>
    <div class="rx-line"><span>Account No.</span><span>{escape(acc['account_number'])}</span></div>
    <div class="rx-line"><span>Account Type</span><span>{escape(acc['type'])}</span></div>
    <hr class="rx-rule" />
    <div class="rx-sec">Last 5 Transactions</div>
    {txn_items_html}
    <hr class="rx-rule" />
    <div class="rx-bal"><span>AVAILABLE BAL.</span><span>{escape(balance_fmt)}</span></div>
    <hr class="rx-rule" />
    <p class="rx-foot">Simulated Kiosk Receipt · Keep for your records</p>
  </div>
</body>
</html>"""

    filename = f"mini_statement_receipt_{acc['account_number']}.html"
    return Response(
        receipt_html,
        mimetype="text/html; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )