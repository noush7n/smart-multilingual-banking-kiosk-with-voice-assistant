"""Fake printer. Real hardware later only has to replace send_to_printer()."""
import time

from flask import current_app


def send_to_printer(job_type):
    """Pretend to print: wait a moment. Swap this function for the real driver later."""
    time.sleep(current_app.config["PRINT_DELAY_SECONDS"])
    return True


def print_document(db, account_id, job_type):
    """Print and record the job in the print_jobs table. Returns True on success."""
    printed = send_to_printer(job_type)
    db.execute(
        "INSERT INTO print_jobs (account_id, job_type, status) VALUES (?, ?, ?)",
        (account_id, job_type, "printed" if printed else "failed"),
    )
    db.commit()
    return printed
