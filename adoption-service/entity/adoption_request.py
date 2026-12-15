from datetime import datetime, timezone


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class AdoptionRequest:
    def __init__(self, request_id, cat_id, cat_name, applicant_name,
                 applicant_email, message=""):
        self.id = request_id
        self.cat_id = cat_id
        self.cat_name = cat_name
        self.applicant_name = applicant_name
        self.applicant_email = applicant_email
        self.message = message
        self.status = "pending"
        self.created_at = now_iso()
        self.decided_at = None

    def to_dict(self):
        return {
            "id": self.id,
            "cat_id": self.cat_id,
            "cat_name": self.cat_name,
            "applicant_name": self.applicant_name,
            "applicant_email": self.applicant_email,
            "message": self.message,
            "status": self.status,
            "created_at": self.created_at,
            "decided_at": self.decided_at,
        }