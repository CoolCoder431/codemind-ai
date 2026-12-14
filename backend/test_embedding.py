
from app.services.embedding_service import generate_embedding

text = """
async def get_user(user_id):
    return await database.find_user(user_id)
"""

vector = generate_embedding(text)

print("Vector dimensions:", len(vector))
print("First 10 values:", vector[:10])
