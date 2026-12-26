from clients import cats_client
from entity.adoption_request import AdoptionRequest, now_iso
from events.publisher import publish_event
from repository.adoption_repository import create_repository

VALID_STATUSES = ("pending", "approved", "rejected")


class ValidationError(Exception):
    pass


class NotFoundError(Exception):
    pass


class ConflictError(Exception):
    pass


class UnavailableError(Exception):
    pass


class AdoptionService:
    def __init__(self, repository=None):
        self.repository = repository or create_repository()

    def create_request(self, data):
        cat_id = data.get("cat_id")
        applicant_name = data.get("applicant_name")
        applicant_email = data.get("applicant_email")
        message = str(data.get("message") or "")

        if not isinstance(cat_id, int) or isinstance(cat_id, bool):
            raise ValidationError("cat_id must be an integer")
        if not isinstance(applicant_name, str) or not applicant_name.strip():
            raise ValidationError("applicant_name is required")
        if not isinstance(applicant_email, str) or "@" not in applicant_email:
            raise ValidationError("applicant_email is invalid")

        try:
            cat = cats_client.get_cat(cat_id)
        except cats_client.CatNotFoundError:
            raise NotFoundError("Cat not found")
        except cats_client.CatsServiceUnavailableError:
            raise UnavailableError("Cats service is unavailable")

        if cat["status"] != "available":
            raise ConflictError("Cat is not available")

        adoption_request = AdoptionRequest(
            None, cat_id, cat["name"],
            applicant_name.strip(), applicant_email.strip(), message,
        )
        self.repository.add(adoption_request)
        publish_event("adoption.requested", adoption_request)
        return adoption_request.to_dict()

    def get_requests(self, status=None, cat_id=None):
        if status is not None and status not in VALID_STATUSES:
            raise ValidationError("status must be pending, approved or rejected")
        return [
            r.to_dict() for r in self.repository.find_all()
            if (status is None or r.status == status)
            and (cat_id is None or r.cat_id == cat_id)
        ]

    def get_request(self, request_id):
        adoption_request = self.repository.find_by_id(request_id)
        if adoption_request is None:
            raise NotFoundError("Adoption request not found")
        return adoption_request.to_dict()

    def approve(self, request_id):
        adoption_request = self._get_pending(request_id)

        # Cats d'abord, puis mise à jour locale
        try:
            cats_client.adopt_cat(adoption_request.cat_id)
        except cats_client.CatNotFoundError:
            raise NotFoundError("Cat not found")
        except cats_client.CatConflictError:
            raise ConflictError("Cat is already adopted")
        except cats_client.CatsServiceUnavailableError:
            raise UnavailableError("Cats service is unavailable")

        adoption_request.status = "approved"
        adoption_request.decided_at = now_iso()
        self.repository.update(adoption_request)
        publish_event("adoption.approved", adoption_request)
        return adoption_request.to_dict()

    def reject(self, request_id):
        adoption_request = self._get_pending(request_id)
        adoption_request.status = "rejected"
        adoption_request.decided_at = now_iso()
        self.repository.update(adoption_request)
        publish_event("adoption.rejected", adoption_request)
        return adoption_request.to_dict()

    def _get_pending(self, request_id):
        adoption_request = self.repository.find_by_id(request_id)
        if adoption_request is None:
            raise NotFoundError("Adoption request not found")
        if adoption_request.status != "pending":
            raise ConflictError("Adoption request is already " + adoption_request.status)
        return adoption_request