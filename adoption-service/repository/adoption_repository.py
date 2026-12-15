# Stockage en mémoire. En phase 5, seul ce fichier sera remplacé par PostgreSQL.


class AdoptionRepository:
    def __init__(self):
        self.requests = []
        self.next_id = 1

    def add(self, adoption_request):
        self.requests.append(adoption_request)
        return adoption_request

    def new_id(self):
        request_id = self.next_id
        self.next_id += 1
        return request_id

    def find_all(self):
        return list(self.requests)

    def find_by_id(self, request_id):
        for adoption_request in self.requests:
            if adoption_request.id == request_id:
                return adoption_request
        return None