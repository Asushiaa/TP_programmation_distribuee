import os

from flask import Flask, jsonify, request

from events.consumer import start_consumer
from service.notification_service import NotFoundError, NotificationService

app = Flask(__name__)

notification_service = NotificationService()


@app.errorhandler(NotFoundError)
def handle_not_found(error):
    return jsonify({"message": str(error)}), 404


# Vérifier que le service fonctionne
@app.route("/", methods=["GET"])
def health_check():
    return jsonify({"message": "Notification service is running"}), 200


# Lister les notifications (filtre optionnel ?recipient=)
@app.route("/notifications", methods=["GET"])
def get_notifications():
    recipient = request.args.get("recipient")
    return jsonify(notification_service.get_notifications(recipient)), 200


# Détail d'une notification
@app.route("/notifications/<int:notification_id>", methods=["GET"])
def get_notification(notification_id):
    return jsonify(notification_service.get_notification(notification_id)), 200


if __name__ == "__main__":
    start_consumer(notification_service)
    port = int(os.environ.get("PORT", 5002))
    app.run(host="0.0.0.0", port=port, debug=False)