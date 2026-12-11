from app.extensions import db

BIGINT_ID = db.BigInteger().with_variant(db.Integer, "sqlite")


class Subject(db.Model):
    __tablename__ = "subjects"
    __table_args__ = (
        db.CheckConstraint("coverage_percent BETWEEN 0 AND 100", name="subjects_coverage_percent_check"),
        db.Index("idx_subjects_user", "user_id"),
    )

    id = db.Column(BIGINT_ID, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Text, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = db.Column(db.Text, nullable=False)
    code = db.Column(db.Text, nullable=True)
    description = db.Column(db.Text, nullable=True)
    color_hex = db.Column(db.Text, nullable=False, default="#4F46E5", server_default="#4F46E5")
    coverage_percent = db.Column(db.Integer, nullable=False, default=0, server_default="0")
    created_at = db.Column(db.BigInteger, nullable=False)
    updated_at = db.Column(db.BigInteger, nullable=False)


class DocumentScan(db.Model):
    __tablename__ = "document_scans"
    __table_args__ = (
        db.CheckConstraint("status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')", name="document_scans_status_check"),
        db.Index("idx_scans_subject", "subject_id"),
    )

    id = db.Column(BIGINT_ID, primary_key=True, autoincrement=True)
    subject_id = db.Column(BIGINT_ID, db.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    title = db.Column(db.Text, nullable=False)
    image_path = db.Column(db.Text, nullable=False)
    extracted_markdown = db.Column(db.Text, nullable=True)
    status = db.Column(db.Text, nullable=False, default="PENDING", server_default="PENDING")
    created_at = db.Column(db.BigInteger, nullable=False)


class ConceptNode(db.Model):
    __tablename__ = "concept_nodes"
    __table_args__ = (
        db.UniqueConstraint("subject_id", "canonical_key", name="uq_concept_nodes_subject_canonical_key"),
        db.CheckConstraint("mastery_status IN ('UNEXPLORED', 'GAP', 'FRAGILE', 'MASTERED')", name="concept_nodes_mastery_status_check"),
        db.CheckConstraint("mastery_score BETWEEN 0 AND 100", name="concept_nodes_mastery_score_check"),
        db.Index("idx_nodes_subject_status", "subject_id", "mastery_status"),
        db.Index("idx_nodes_next_review", "next_review_at"),
    )

    id = db.Column(BIGINT_ID, primary_key=True, autoincrement=True)
    subject_id = db.Column(BIGINT_ID, db.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    document_id = db.Column(BIGINT_ID, db.ForeignKey("document_scans.id", ondelete="SET NULL"), nullable=True)
    canonical_key = db.Column(db.Text, nullable=False)
    title = db.Column(db.Text, nullable=False)
    summary = db.Column(db.Text, nullable=False)
    formula_latex = db.Column(db.Text, nullable=True)
    mastery_status = db.Column(db.Text, nullable=False, default="UNEXPLORED", server_default="UNEXPLORED")
    mastery_score = db.Column(db.Integer, nullable=False, default=0, server_default="0")
    pos_x = db.Column(db.Float, nullable=False, default=0.0, server_default="0.0")
    pos_y = db.Column(db.Float, nullable=False, default=0.0, server_default="0.0")
    last_reviewed_at = db.Column(db.BigInteger, nullable=True)
    next_review_at = db.Column(db.BigInteger, nullable=True)
    created_at = db.Column(db.BigInteger, nullable=False)
