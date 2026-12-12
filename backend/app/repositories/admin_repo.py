from typing import Optional
from sqlalchemy.orm import Session
from backend.app.models.admin import Admin


class AdminRepository:
    """Data Access Repository for Admin entities."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_username(self, username: str) -> Optional[Admin]:
        return self.db.query(Admin).filter(Admin.username == username).first()

    def get_by_id(self, admin_id: int) -> Optional[Admin]:
        return self.db.query(Admin).filter(Admin.id == admin_id).first()

    def create(self, admin: Admin) -> Admin:
        self.db.add(admin)
        self.db.commit()
        self.db.refresh(admin)
        return admin
