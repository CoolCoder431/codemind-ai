from pprint import pprint
from app.services.rag_service import answer_repository_question

result = answer_repository_question(
    question="How is a new repository created and saved to the database?",
    repository_id=1
)

print("\nANSWER:\n")
print(result["answer"])

print("\nSOURCES:\n")
pprint(result["sources"])