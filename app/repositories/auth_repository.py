from sqlalchemy import select
from app.extensions import db
from app.models.user import User
from app.models.auth import OtpChallenge, PasswordResetGrant, AuthSession, AuthRateLimit


class AuthRepository:
    @staticmethod
    def user_by_email(email, lock=False):
        query = select(User).where(db.func.lower(db.func.trim(User.email)) == email)
        if lock:
            query = query.with_for_update()
        return db.session.execute(query).scalar_one_or_none()

    @staticmethod
    def challenge(challenge_id, lock=False):
        query = select(OtpChallenge).where(OtpChallenge.challenge_id == challenge_id)
        return db.session.execute(query.with_for_update() if lock else query).scalar_one_or_none()

    @staticmethod
    def grant(digest, lock=False):
        query = select(PasswordResetGrant).where(PasswordResetGrant.token_digest == digest)
        return db.session.execute(query.with_for_update() if lock else query).scalar_one_or_none()

    @staticmethod
    def session(session_id, lock=False):
        query = select(AuthSession).where(AuthSession.id == session_id)
        return db.session.execute(query.with_for_update() if lock else query).scalar_one_or_none()

    @staticmethod
    def rate_bucket(key):
        return db.session.execute(select(AuthRateLimit).where(AuthRateLimit.bucket_key == key).with_for_update()).scalar_one_or_none()
