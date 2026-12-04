from app.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Text, primary_key=True)
    full_name = db.Column(db.Text, nullable=False)
    email = db.Column(db.Text, unique=True, nullable=True)
    avatar_url = db.Column(db.Text, nullable=True)
    university = db.Column(db.Text, nullable=True)
    major = db.Column(db.Text, nullable=True)
    auth_provider = db.Column(db.Text, nullable=False, default="GUEST", server_default="GUEST")
    created_at = db.Column(db.BigInteger, nullable=False)

