from app.services.vector_store import client, COLLECTION_NAME

info = client.get_collection(COLLECTION_NAME)

print("Total vectors:", info.points_count)

results = client.scroll(
    collection_name=COLLECTION_NAME,
    limit=10,
    with_payload=True,
    with_vectors=False
)

for point in results[0]:
    print("\nChunk ID:", point.payload["chunk_id"])
    print("Function:", point.payload["qualified_name"])
    print("File:", point.payload["file_path"])
    print(
        "Lines:",
        point.payload["start_line"],
        "-",
        point.payload["end_line"]
    )