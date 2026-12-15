# Stockage en mémoire. En phase 5, seul ce fichier sera remplacé par une base de données.
import threading


class NotificationRepository:
    def __init__(self):
        self.notifications = []
        self.next_id = 1
        self.lock = threading.Lock()  # le consommateur Redis tourne dans un autre thread

    def add_if_new(self, build_notification, event_id):
        # Idempotence : un même événement ne crée jamais deux notifications
        with self.lock:
            if any(n.event_id == event_id for n in self.notifications):
                return None
            notification = build_notification(self.next_id)
            self.next_id += 1
            self.notifications.append(notification)
            return notification

    def find_all(self):
        with self.lock:
            return list(self.notifications)

    def find_by_id(self, notification_id):
        with self.lock:
            for notification in self.notifications:
                if notification.id == notification_id:
                    return notification
            return None