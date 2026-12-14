from entity.cat import Cat

VALID_STATUSES = ("available", "adopted")


class CatService:
    def __init__(self):
        self.cats = [
            Cat(1, "Milo", "Européen", 2),
            Cat(2, "Luna", "Siamois", 4, "adopted"),
            Cat(3, "Minouche", "Européen", 3),
            Cat(4, "Rika", "Chartreux", 5),
            Cat(5, "Kevninouche", "Inconnu", 1),
        ]

    def get_all_cats(self, status=None):
        return [
            cat.to_dict() for cat in self.cats
            if status is None or cat.status == status
        ]

    def get_cat_by_id(self, cat_id):
        for cat in self.cats:
            if cat.id == cat_id:
                return cat.to_dict()
        return None

    def update_cat_status(self, cat_id, new_status):
        for cat in self.cats:          # on modifie l'objet Cat, pas une copie
            if cat.id == cat_id:
                cat.status = new_status
                return cat.to_dict()
        return None