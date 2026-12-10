from app.extensions import db


class Subject(db.Model):
    __tablename__ = "subjects"
    __table_args__ = (
        db.CheckConstraint("coverage_percent BETWEEN 0 AND 100", name="subjects_coverage_percent_check"),
        db.Index("idx_subjects_user", "user_id"),
    )

    id = db.Column(db.BigInteger().with_variant(db.Integer, "sqlite"), primary_key=True, autoincrement=True)
    user_id = db.Column(db.Text, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = db.Column(db.Text, nullable=False)
    code = db.Column(db.Text, nullable=True)
    description = db.Column(db.Text, nullable=True)
    color_hex = db.Column(db.Text, nullable=False, default="#4F46E5", server_default="#4F46E5")
    coverage_percent = db.Column(db.Integer, nullable=False, default=0, server_default="0")
    created_at = db.Column(db.BigInteger, nullable=False)
    updated_at = db.Column(db.BigInteger, nullable=False)
