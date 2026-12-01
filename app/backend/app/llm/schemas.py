"""Formato JSON exigido da IA. Enviado como schema ao Ollama (format) e a servidores OpenAI-compatíveis (json_schema)."""

EVALUATION = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["atendida", "parcial", "ausente"]},
        "summary": {"type": "string"},
        "confidence": {"type": "number"},
        "criteria": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"},
            "status": {"type": "string", "enum": ["atende", "parcial", "nao"]},
            "quote": {"type": "string"},
            "chunk_id": {"type": "integer"},
        }, "required": ["id", "status", "quote", "chunk_id"]}},
    },
    "required": ["status", "summary", "confidence", "criteria"],
}

EVALUATION_BATCH = {
    "type": "object",
    "properties": {"tasks": {"type": "array", "items": {
        "type": "object",
        "properties": {"task_id": {"type": "string"}, **EVALUATION["properties"]},
        "required": ["task_id", *EVALUATION["required"]],
    }}},
    "required": ["tasks"],
}

INTERVIEW = {
    "type": "object",
    "properties": {"questions": {"type": "array", "items": {"type": "object", "properties": {
        "question": {"type": "string"},
        "criterion_ids": {"type": "array", "items": {"type": "string"}},
        "artifact": {"type": "string"},
    }, "required": ["question", "criterion_ids", "artifact"]}}},
    "required": ["questions"],
}

INTERPRET = {
    "type": "object",
    "properties": {
        "intent": {"type": "string", "enum": ["resposta", "duvida", "conversa"]},
        "reply": {"type": "string"},
        "criteria": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "status": {"type": "string", "enum": ["atende", "parcial", "nao"]}},
            "required": ["id", "status"]}},
        "comment": {"type": "string"},
    },
    "required": ["intent", "reply", "criteria", "comment"],
}

NARRATIVE = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "strengths": {"type": "array", "items": {"type": "string"}},
        "improvements": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["summary", "strengths", "improvements"],
}
