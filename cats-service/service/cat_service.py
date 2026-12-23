from repository.cat_repository import create_repository

VALID_STATUSES = ("available", "adopted")


class CatService:
    def __init__(self, repository=None):
        self.repository = repository or create_repository()

    def get_all_cats(self, status=None):
        return [
            cat.to_dict() for cat in self.repository.find_all()
            if status is None or cat.status == status
        ]

    def get_cat_by_id(self, cat_id):
        cat = self.repository.find_by_id(cat_id)
        return cat.to_dict() if cat else None

    def update_cat_status(self, cat_id, new_status):
        cat = self.repository.update_status(cat_id, new_status)
        return cat.to_dict() if cat else None