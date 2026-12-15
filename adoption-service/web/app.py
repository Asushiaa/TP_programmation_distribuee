import os

from flask import Flask, jsonify, request

from service.adoption_service import (
    AdoptionService, ConflictError, NotFoundError, UnavailableError, ValidationError,
)

app = Flask(__name__)

adoption_service = AdoptionService()


# Erreurs métier -> codes HTTP
@app.errorhandler(ValidationError)
def handle_validation(error):
    return jsonify({"message": str(error)}), 400


@app.errorhandler(NotFoundError)
def handle_not_found(error):
    return jsonify({"message": str(error)}), 404


@app.errorhandler(ConflictError)
def handle_conflict(error):
    return jsonify({"message": str(error)}), 409


@app.errorhandler(UnavailableError)
def handle_unavailable(error):
    return jsonify({"message": str(error)}), 503


# Vérifier que le service fonctionne
@app.route("/", methods=["GET"])
def health_check():
    return jsonify({"message": "Adoption service is running"}), 200


# Déposer une demande d'adoption
@app.route("/adoptions", methods=["POST"])
def create_adoption():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"message": "A JSON object is required"}), 400
    return jsonify(adoption_service.create_request(data)), 201


# Lister les demandes (filtres optionnels ?status= et ?cat_id=)
@app.route("/adoptions", methods=["GET"])
def get_adoptions():
    status = request.args.get("status")
    cat_id = request.args.get("cat_id", type=int)
    return jsonify(adoption_service.get_requests(status, cat_id)), 200


# Détail d'une demande
@app.route("/adoptions/<int:request_id>", methods=["GET"])
def get_adoption(request_id):
    return jsonify(adoption_service.get_request(request_id)), 200


# Accepter ou refuser une demande
@app.route("/adoptions/<int:request_id>", methods=["PUT"])
def decide_adoption(request_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"message": "A JSON object is required"}), 400

    action = data.get("action")
    if action == "approve":
        return jsonify(adoption_service.approve(request_id)), 200
    if action == "reject":
        return jsonify(adoption_service.reject(request_id)), 200

    # demande inconnue -> 404 avant de juger l'action
    adoption_service.get_request(request_id)
    return jsonify({"message": "action must be approve or reject"}), 400


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=False)