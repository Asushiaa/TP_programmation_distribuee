from entity.notification import Notification
from repository.notification_repository import NotificationRepository

MESSAGES = {
    "adoption.requested": (
        "Demande d'adoption reçue",
        "Bonjour {applicant_name}, nous avons bien reçu votre demande d'adoption pour {cat_name}.",
    ),
    "adoption.approved": (
        "Demande d'adoption acceptée",
        "Bonne nouvelle {applicant_name} : votre demande d'adoption pour {cat_name} est acceptée !",
    ),
    "adoption.rejected": (
        "Demande d'adoption refusée",
        "Bonjour {applicant_name}, votre demande d'adoption pour {cat_name} n'a pas été retenue.",
    ),
}


class NotFoundError(Exception):
    pass


class NotificationService:
    def __init__(self, repository=None):
        self.repository = repository or NotificationRepository()

    def handle_event(self, event):
        event_type = event.get("event_type")
        if event_type not in MESSAGES:
            return None  # événement inconnu : ignoré

        data = event["data"]
        subject, body_template = MESSAGES[event_type]
        body = body_template.format(**data)

        def build(notification_id):
            return Notification(
                notification_id, event["event_id"], event_type,
                data["applicant_email"], subject, body,
            )

        return self.repository.add_if_new(build, event["event_id"])

    def get_notifications(self, recipient=None):
        return [
            n.to_dict() for n in self.repository.find_all()
            if recipient is None or n.recipient_email == recipient
        ]

    def get_notification(self, notification_id):
        notification = self.repository.find_by_id(notification_id)
        if notification is None:
            raise NotFoundError("Notification not found")
        return notification.to_dict()