from app.services.vector_store import client, initialize_collection

print(initialize_collection())

collections = client.get_collections()

print("Available collections:")
for collection in collections.collections:
    print(collection.name)
    