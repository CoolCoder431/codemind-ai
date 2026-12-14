from app.module_alias import helper as repository_service


def run_another():
    return repository_service.create_repository()
