from datetime import datetime, timezone


class Notification:
    def __init__(self, notification_id, event_id, event_type, recipient_email, subject, body):
        self.id = notification_id
        self.event_id = event_id
        self.event_type = event_type
        self.recipient_email = recipient_email
        self.subject = subject
        self.body = body
        self.created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def to_dict(self):
        return {
            "id": self.id,
            "event_id": self.event_id,
            "event_type": self.event_type,
            "recipient_email": self.recipient_email,
            "subject": self.subject,
            "body": self.body,
            "created_at": self.created_at,
        }