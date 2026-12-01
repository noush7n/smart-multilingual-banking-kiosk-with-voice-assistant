from html import escape
import re
from flask import Blueprint, Response, jsonify, request
from backend.db import get_db


bp = Blueprint("passbook", __name__)


def _clean_account_no(value) -> str:
    return re.sub(r"\D", "", str(value or "")).strip()


@bp.post("/passbook/print")
def print_passbook():
    _doc = request.files.get("document")
    json_body = request.get_json(silent=True) or {}
    raw_account_no = request.form.get("account_no") or json_body.get("account_no") or ""
    account_no = _clean_account_no(raw_account_no)

    if not account_no:
        return jsonify({"status": "error", "message": "Account number is required"}), 400

    db = get_db()
    acc = db.execute(
        """
        SELECT id, account_number, holder_name, type, ifsc_code,
               branch_name, opened_on, mobile_number, nominee_name,
               kyc_status, balance_paise, passbook_last_txn_id
        FROM accounts
        WHERE account_number = ?
        """,
        (account_no,),
    ).fetchone()

    if not acc:
        return jsonify({"status": "error", "message": "Account not found"}), 404

    last_printed_id = acc["passbook_last_txn_id"] or 0
    tx_rows = db.execute(
        """
        SELECT id, txn_date AS date, description AS desc, txn_type,
               channel, amount_paise, balance_after_paise
        FROM transactions
        WHERE account_id = ? AND id > ?
        ORDER BY id ASC
        """,
        (acc["id"], last_printed_id),
    ).fetchall()

    if not tx_rows:
        tx_rows = db.execute(
            """
            SELECT id, txn_date AS date, description AS desc, txn_type,
                   channel, amount_paise, balance_after_paise
            FROM transactions
            WHERE account_id = ?
            ORDER BY id DESC
            LIMIT 10
            """,
            (acc["id"],),
        ).fetchall()
        tx_rows = list(reversed(tx_rows))

    max_txn_id = max([r["id"] for r in tx_rows], default=last_printed_id)
    db.execute(
        "UPDATE accounts SET passbook_last_txn_id = ? WHERE id = ?",
        (max(last_printed_id, max_txn_id), acc["id"]),
    )
    db.execute(
        "INSERT INTO print_jobs (account_id, job_type, status) VALUES (?, 'passbook', 'completed')",
        (acc["id"],),
    )
    db.commit()

    return jsonify({
        "status": "ok",
        "account": {
            "account_number": acc["account_number"],
            "holder_name": acc["holder_name"],
            "account_type": acc["type"],
            "ifsc_code": acc["ifsc_code"],
            "branch_name": acc["branch_name"],
            "opened_on": acc["opened_on"],
            "mobile_number": acc["mobile_number"],
            "nominee_name": acc["nominee_name"],
            "kyc_status": acc["kyc_status"],
            "balance": round((acc["balance_paise"] or 0) / 100, 2),
        },
        "transactions": [
            {
                "date": r["date"],
                "desc": r["desc"],
                "channel": r["channel"],
                "type": "CR" if r["txn_type"] == "CREDIT" else "DR",
                "amount": round((r["amount_paise"] or 0) / 100, 2),
                "balance_after": round((r["balance_after_paise"] or 0) / 100, 2),
            }
            for r in tx_rows
        ],
    })


@bp.post("/passbook/download")
def download_passbook():
    data = request.get_json(silent=True) or {}
    account_no = _clean_account_no(data.get("account_no"))
    source_file = str(data.get("source_file") or "").strip()

    if not account_no:
        return jsonify({"status": "error", "message": "Account number is required"}), 400

    db = get_db()
    acc = db.execute(
        """
        SELECT id, account_number, holder_name, type, ifsc_code,
               branch_name, opened_on, mobile_number, nominee_name,
               kyc_status, balance_paise, passbook_last_txn_id
        FROM accounts
        WHERE account_number = ?
        """,
        (account_no,),
    ).fetchone()

    if not acc:
        return jsonify({"status": "error", "message": "Account not found"}), 404

    tx_rows = db.execute(
        """
        SELECT txn_date, description, txn_type, channel, amount_paise, balance_after_paise
        FROM transactions
        WHERE account_id = ?
        ORDER BY id DESC
        LIMIT 10
        """,
        (acc["id"],),
    ).fetchall()
    tx_rows = list(reversed(tx_rows))

    balance_fmt = f"₹{(acc['balance_paise'] or 0) / 100:,.2f}"
    rows_html = "".join(
        f"""
        <tr>
            <td>{escape(str(r['txn_date']))}</td>
            <td>{escape(str(r['description']))}</td>
            <td>{escape(str(r['channel']))}</td>
            <td>{'CR' if r['txn_type'] == 'CREDIT' else 'DR'}</td>
            <td class="num">{'+' if r['txn_type'] == 'CREDIT' else '-'} ₹{(r['amount_paise'] or 0) / 100:,.2f}</td>
            <td class="num">₹{(r['balance_after_paise'] or 0) / 100:,.2f}</td>
        </tr>
        """
        for r in tx_rows
    ) or '<tr><td colspan="6">No transactions found.</td></tr>'

    source_line = (
        f"<p class='meta-sub'><strong>Blank Page Sheet:</strong> {escape(source_file)}</p>"
        if source_file
        else ""
    )

    doc_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Passbook Record - {escape(acc['account_number'])}</title>
<style>
  body {{
    font-family: "Segoe UI", Arial, sans-serif;
    background: #f4f6f9;
    color: #16202a;
    margin: 0;
    padding: 28px;
  }}
  .sheet {{
    max-width: 820px;
    margin: 0 auto;
    background: #ffffff;
    border: 1px solid #d5dde5;
    border-radius: 10px;
    padding: 28px 32px;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.06);
  }}
  .header {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    border-bottom: 2px solid #1d4ed8;
    padding-bottom: 14px;
    margin-bottom: 20px;
  }}
  .header h1 {{
    margin: 0;
    font-size: 22px;
    color: #0f172a;
  }}
  .badge {{
    font-size: 13px;
    font-weight: 600;
    color: #1d4ed8;
    background: #eff6ff;
    padding: 4px 10px;
    border-radius: 999px;
  }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px 24px;
    margin-bottom: 22px;
    font-size: 14px;
  }}
  .field strong {{
    color: #334155;
  }}
  .meta-sub {{
    margin: 0 0 18px;
    font-size: 13px;
    color: #475569;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 13.5px;
  }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 9px 10px;
    text-align: left;
  }}
  th {{
    background: #f1f5f9;
    color: #0f172a;
    font-weight: 600;
  }}
  td.num, th.num {{
    text-align: right;
  }}
  @media print {{
    body {{ background: #fff; padding: 0; }}
    .sheet {{ box-shadow: none; border: none; max-width: 100%; }}
  }}
</style>
</head>
<body>
  <div class="sheet">
    <div class="header">
      <h1>Passbook Print Statement</h1>
      <span class="badge">{escape(acc['branch_name'])}</span>
    </div>
    {source_line}
    <div class="grid">
      <div class="field"><strong>Account Holder:</strong> {escape(acc['holder_name'])}</div>
      <div class="field"><strong>Account Number:</strong> {escape(acc['account_number'])}</div>
      <div class="field"><strong>Account Type:</strong> {escape(acc['type'])}</div>
      <div class="field"><strong>IFSC Code:</strong> {escape(acc['ifsc_code'])}</div>
      <div class="field"><strong>Branch:</strong> {escape(acc['branch_name'])}</div>
      <div class="field"><strong>KYC Status:</strong> {escape(acc['kyc_status'])}</div>
      <div class="field"><strong>Nominee:</strong> {escape(acc['nominee_name'])}</div>
      <div class="field"><strong>Available Balance:</strong> {escape(balance_fmt)}</div>
    </div>
    <table>
      <thead>
        <tr>
          <th>Date & Time</th>
          <th>Description</th>
          <th>Channel</th>
          <th>Type</th>
          <th class="num">Amount</th>
          <th class="num">Balance After</th>
        </tr>
      </thead>
      <tbody>
        {rows_html}
      </tbody>
    </table>
  </div>
</body>
</html>"""

    filename = f"passbook_{acc['account_number']}.html"
    return Response(
        doc_html,
        mimetype="text/html; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )