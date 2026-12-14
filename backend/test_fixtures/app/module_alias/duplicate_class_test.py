class RepositoryService:
    def delete_repository(self):
        return "Repository deleted"


def run_duplicate_class_test():
    service = RepositoryService()
    return service.create_repository()
