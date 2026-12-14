from app.services.file_scanner import scan_repository

files = scan_repository("storage/repositories/1")

for file in files:
    print(file)

print(f"\nTotal files found: {len(files)}")