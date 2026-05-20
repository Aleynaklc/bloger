import json
import time

from ..extensions import db


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    timestamp = db.Column(db.Float, index=True, default=time.time)
    payload_json = db.Column(db.Text)
    is_read = db.Column(db.Boolean, default=False)

    def get_payload(self) -> dict:
        return json.loads(self.payload_json or "{}")
