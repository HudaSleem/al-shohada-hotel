import os
import time
from datetime import datetime, timezone

from supabase import create_client
from ai_service import analyze_complaint, NEEDS_REVIEW


# Supabase connection
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError("Supabase environment variables are missing.")

supabase = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)


# Process complaints waiting for AI classification.
def process_pending_complaints():

    response = (
        supabase.table("complaints")
        .select("*")
        .eq("ai_status", "Pending AI Analysis")
        .limit(5)
        .execute()
    )

    complaints = response.data or []

    for complaint in complaints:

        complaint_db_id = complaint.get("id")
        complaint_ref = complaint.get("complaint_ref")

        complaint_text = complaint.get("complaint", "")
        language = complaint.get("language", "English")

        if not complaint_db_id:
            continue

        try:

            # Run the AI model after the complaint has been saved.
            result = analyze_complaint(
                complaint_text,
                language
            )

            department = result.get(
                "department",
                NEEDS_REVIEW
            )

            # Update the complaint after AI classification.
            update_record = {
                "department": department,
                "ai_status": (
                    "Completed"
                    if department != NEEDS_REVIEW
                    else "Needs Review"
                ),
                "analysis_error": None,
                "updated_at": datetime.now(
                    timezone.utc
                ).isoformat()
            }

            (
                supabase.table("complaints")
                .update(update_record)
                .eq("id", complaint_db_id)
                .execute()
            )

            print(
                f"AI classification completed for "
                f"complaint {complaint_ref}: {department}"
            )

        except Exception as error:

            # Keep the complaint saved even if AI classification fails.
            update_record = {
                "department": NEEDS_REVIEW,
                "ai_status": "Needs Review",
                "analysis_error": str(error),
                "updated_at": datetime.now(
                    timezone.utc
                ).isoformat()
            }

            (
                supabase.table("complaints")
                .update(update_record)
                .eq("id", complaint_db_id)
                .execute()
            )

            print(
                f"AI classification failed for "
                f"complaint {complaint_ref}: {error}"
            )


# Keep the worker running and check for pending complaints.
while True:

    try:
        process_pending_complaints()

    except Exception as error:
        print("Worker error:", error)

    time.sleep(10)
