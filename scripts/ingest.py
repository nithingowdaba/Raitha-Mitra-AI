"""
ingest.py
=========
Reads chunks.json (produced by chunk_documents.py),
embeds every chunk with all-MiniLM-L6-v2,
and persists them to ChromaDB with full metadata.

Usage:
  Step 1:  python scripts/chunk_documents.py   # build chunks.json
  Step 2:  python scripts/ingest.py            # embed + store in ChromaDB
"""

import json
import sys
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

CHUNKS_FILE    = Path(__file__).parent.parent / "data" / "chunks.json"
CHROMA_DB_PATH = Path(__file__).parent.parent / "data" / "chroma_db"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_NAME = "kisan_schemes"

def run_ingestion():
    if not CHUNKS_FILE.exists():
        log.error(f"chunks.json not found. Run: python scripts/chunk_documents.py first")
        sys.exit(1)

    chunks = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))
    log.info(f"Loaded {len(chunks)} chunks from {CHUNKS_FILE}")

    from langchain_community.embeddings import HuggingFaceEmbeddings
    from langchain_community.vectorstores import Chroma
    from langchain.schema import Document

    log.info(f"Loading embedding model: {EMBEDDING_MODEL}")
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )

    CHROMA_DB_PATH.mkdir(parents=True, exist_ok=True)

    documents = [
        Document(page_content=c["text"], metadata=c["metadata"])
        for c in chunks
    ]

    log.info(f"Embedding {len(documents)} chunks in batches of 100...")
    BATCH = 100
    vectorstore = None

    for i in range(0, len(documents), BATCH):
        batch = documents[i : i + BATCH]
        log.info(f"  Batch {i//BATCH + 1}/{(len(documents)-1)//BATCH + 1}")
        if vectorstore is None:
            vectorstore = Chroma.from_documents(
                documents=batch,
                embedding=embeddings,
                persist_directory=str(CHROMA_DB_PATH),
                collection_name=COLLECTION_NAME,
            )
        else:
            vectorstore.add_documents(batch)

    vectorstore.persist()
    log.info(f"Done! {len(documents)} chunks stored in ChromaDB at {CHROMA_DB_PATH}")

    log.info("\nSanity check retrieval:")
    for tq in [
        "bore well subsidy Karnataka farmers",
        "ragi income support scheme Hassan",
        "solar pump 10 percent cost",
    ]:
        results = vectorstore.similarity_search_with_relevance_scores(tq, k=1)
        if results:
            doc, score = results[0]
            log.info(f"  '{tq[:45]}' → [{doc.metadata['scheme']}] score={score:.3f}")

if __name__ == "__main__":
    run_ingestion()
