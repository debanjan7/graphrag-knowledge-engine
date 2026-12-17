# GraphRAG Knowledge Engine

A graph-retrieval starter built with FastAPI and Neo4j. It extracts candidate entities from submitted text, stores document provenance and entity relationships, then retrieves neighboring graph facts for a natural-language question.

> The included entity extractor is a small heuristic baseline, not a production-grade information extraction model. Replace it with LLM structured extraction and ontology validation for domain use.

## Run
```bash
cp .env.example .env
docker compose up --build
```
Neo4j Browser: http://localhost:7474 | API docs: http://localhost:8000/docs

## API
- `POST /documents`: submit text and extract entities.
- `POST /ask`: retrieve graph entities and neighboring relationships.
- `GET /health`: verify Neo4j connectivity.

## Architecture
```mermaid
flowchart TD
 A[Documents] --> B[Entity extraction]
 B --> C[(Neo4j graph)]
 B --> D[Document provenance]
 Q[Question] --> E[Entity matching]
 E --> C
 C --> F[Neighbor retrieval]
 D --> F
 F --> G[Graph facts for answer]
```

Next steps: define a controlled ontology, extract typed predicates, add vector search for passage retrieval, implement multi-hop traversal, and evaluate graph recall and answer faithfulness.
