# Multi-language ingestion (initial milestone)

## Supported source extensions

- Python: `.py`
- JavaScript / JSX: `.js`, `.jsx`, `.mjs`, `.cjs`
- TypeScript / TSX: `.ts`, `.tsx`, `.mts`, `.cts`
- Java: `.java`

Python continues to use the existing built-in `ast` parser. JavaScript,
TypeScript/TSX and Java use Tree-sitter. JSX uses the JavaScript grammar.

## Install and pre-download grammars

From the backend directory, activate the existing virtual environment and run:

```bash
pip install -r requirements.txt
python -c 'from tree_sitter_language_pack import Pack; Pack.new().download(["javascript", "typescript", "tsx", "java"])'
```

The grammar bundles are downloaded and cached on first setup. The first
download requires internet access. Subsequent parsing uses the local cache.

## What this milestone provides

- Mixed-language source discovery and ingestion.
- Structural extraction of common functions, methods, classes, interfaces,
  enums and type aliases where the grammar exposes those nodes.
- Import statement capture.
- Language, file path and line metadata on indexed chunks.
- Shared chunking, embedding, Qdrant storage and RAG retrieval.

## Current limitations

- Dependency graph, impact analysis and execution tracing remain Python-only
  in this milestone. They use the existing Python-specific analyzer and will
  need language-specific resolution work before those features can be claimed
  for JavaScript, TypeScript or Java.
- Tree-sitter is syntax-aware and can recover partial trees from malformed
  source. A recovered parse is not a guarantee that every declaration was
  extracted.
- Unsupported files discovered by the scanner are skipped by ingestion.
