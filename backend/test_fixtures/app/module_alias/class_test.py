class RepositoryService:
    def create_repository(self):
        return "Repository created"


def run_class_test():
    service = RepositoryService()
    return service.create_repository()
