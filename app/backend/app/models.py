"""Entidades: avaliação, documento, trecho, resultado por tarefa (com critérios e evidências) e entrevista."""
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now():
    return datetime.now(timezone.utc)


class Assessment(Base):
    __tablename__ = "assessments"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_name: Mapped[str] = mapped_column(String(200))
    scope: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    documents: Mapped[list["Document"]] = relationship(back_populates="assessment", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"))
    filename: Mapped[str] = mapped_column(String(300))
    parser: Mapped[str] = mapped_column(String(40))          # pdf, docx, xlsx, txt, sbom, sarif, pipeline
    evidence_class: Mapped[str] = mapped_column(String(20))  # documento | artefato | registro
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    assessment: Mapped[Assessment] = relationship(back_populates="documents")
    chunks: Mapped[list["Chunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")


class Chunk(Base):
    __tablename__ = "chunks"
    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    idx: Mapped[int] = mapped_column(Integer)
    page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    text: Mapped[str] = mapped_column(Text)
    document: Mapped[Document] = relationship(back_populates="chunks")


class TaskResult(Base):
    """Resultado de uma tarefa SSDF. `criteria` guarda, por critério:
    {id, ai_status, quote, chunk_id, doc_id, doc_name, page, quote_verified, evidence_class, has_date, has_result,
     declaration, status (validado), evidence (validado)}"""
    __tablename__ = "task_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"), index=True)
    task_id: Mapped[str] = mapped_column(String(10))
    ai_status: Mapped[str] = mapped_column(String(10), default="ausente")  # atendida | parcial | ausente
    ai_summary: Mapped[str] = mapped_column(Text, default="")
    ai_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    ai_provider: Mapped[str] = mapped_column(String(40), default="")
    discarded_quotes: Mapped[int] = mapped_column(Integer, default=0)
    criteria: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(12), default="pending")  # pending | validated
    na: Mapped[bool] = mapped_column(Boolean, default=False)
    reviewer: Mapped[str] = mapped_column(String(120), default="")
    note: Mapped[str] = mapped_column(Text, default="")
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class InterviewTurn(Base):
    __tablename__ = "interview_turns"
    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"), index=True)
    task_id: Mapped[str] = mapped_column(String(10))
    criterion_ids: Mapped[list] = mapped_column(JSON, default=list)
    question: Mapped[str] = mapped_column(Text)
    artifact_requested: Mapped[str] = mapped_column(Text, default="")
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    respondent: Mapped[str] = mapped_column(String(120), default="")
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    skipped: Mapped[bool] = mapped_column(Boolean, default=False)        # entrevistado pulou a pergunta
    attachments: Mapped[list] = mapped_column(JSON, default=list)        # arquivos anexados como prova na resposta
    chat: Mapped[list | None] = mapped_column(JSON, nullable=True)       # conversa desta pergunta: [{role, text, at, intent}]

    @property
    def closed(self) -> bool:
        return self.answer is not None or bool(self.skipped)
