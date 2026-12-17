import os
import re

from fastapi import FastAPI, HTTPException
from neo4j import GraphDatabase
from pydantic import BaseModel, Field

app = FastAPI(title="GraphRAG Knowledge Engine", version="1.0.0")
driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI", "bolt://localhost:7687"),
    auth=(
        os.getenv("NEO4J_USER", "neo4j"),
        os.getenv("NEO4J_PASSWORD", "change-this-password"),
    ),
)


class DocumentInput(BaseModel):
    text: str = Field(min_length=10, max_length=100000)
    source: str = "inline"


class AskInput(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    limit: int = Field(default=10, ge=1, le=50)


def extract_entities(text: str) -> list[str]:
    candidates = re.findall(
        r"\b(?:[A-Z][a-zA-Z0-9&.-]*)(?:\s+[A-Z][a-zA-Z0-9&.-]*)*\b", text
    )
    return sorted({item.strip(".,;:") for item in candidates if len(item) > 1})


@app.on_event("shutdown")
def shutdown():
    driver.close()


@app.get("/health")
def health():
    try:
        driver.verify_connectivity()
        return {"status": "ok", "neo4j": "connected"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/documents")
def ingest_document(request: DocumentInput):
    names = extract_entities(request.text)
    with driver.session() as session:
        session.run(
            "MERGE (d:Document {source: $source}) SET d.text = $text",
            source=request.source,
            text=request.text,
        )
        for name in names:
            session.run("MERGE (e:Entity {name: $name})", name=name)
            session.run(
                "MATCH (d:Document {source: $source}), (e:Entity {name: $name}) "
                "MERGE (d)-[:MENTIONS]->(e)",
                source=request.source,
                name=name,
            )
        for left, right in zip(names, names[1:]):
            session.run(
                "MATCH (a:Entity {name: $left}), (b:Entity {name: $right}) "
                "MERGE (a)-[:CO_MENTIONED_WITH {source: $source}]->(b)",
                left=left,
                right=right,
                source=request.source,
            )
    return {"source": request.source, "entities": names, "entity_count": len(names)}


@app.post("/ask")
def ask(request: AskInput):
    terms = [term for term in request.question.split() if len(term) > 2]
    with driver.session() as session:
        records = session.run(
            "MATCH (e:Entity) "
            "WHERE any(term IN $terms WHERE toLower(e.name) CONTAINS toLower(term)) "
            "OPTIONAL MATCH (e)-[r]-(neighbor:Entity) "
            "RETURN e.name AS entity, type(r) AS relationship, neighbor.name AS neighbor "
            "LIMIT $limit",
            terms=terms,
            limit=request.limit,
        )
        facts = [record.data() for record in records]

    if not facts:
        return {"answer": "No matching graph facts found.", "facts": []}
    statements = [
        f"{fact['entity']} --{fact['relationship'] or 'no relation'}--> {fact['neighbor'] or ''}"
        for fact in facts
    ]
    return {"answer": "Retrieved graph facts: " + "; ".join(statements), "facts": facts}
