# by ment0r_tg

import json
from datetime import datetime
from typing import Optional, List
from sqlalchemy import BigInteger, String, Boolean, DateTime, Text, Integer, ForeignKey, Float
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    first_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    last_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="viewer")
    permissions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    added_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    
    comments: Mapped[List["Comment"]] = relationship("Comment", back_populates="user")
    assigned_campaigns: Mapped[List["CampaignAssignment"]] = relationship("CampaignAssignment", back_populates="user")
    notification_settings: Mapped[Optional["UserNotificationSettings"]] = relationship("UserNotificationSettings", back_populates="user", uselist=False)
    
    def get_permissions(self) -> List[str]:
        if not self.permissions:
            return []
        try:
            return json.loads(self.permissions)
        except json.JSONDecodeError:
            return []
    
    def set_permissions(self, permissions: List[str]) -> None:
        self.permissions = json.dumps(permissions)
    
    def has_permission(self, permission: str) -> bool:
        perms = self.get_permissions()
        if permission in perms:
            return True
        from ..config import ROLE_PERMISSIONS
        role_perms = ROLE_PERMISSIONS.get(self.role, [])
        return permission in role_perms
    
    def __repr__(self) -> str:
        return f"<User {self.telegram_id} (@{self.username}) - {self.role}>"

class Setting(Base):
    __tablename__ = "settings"
    
    key: Mapped[str] = mapped_column(String(255), primary_key=True)
    value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self) -> str:
        return f"<Setting {self.key}={self.value}>"

class Comment(Base):
    __tablename__ = "comments"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.telegram_id"), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    
    user: Mapped["User"] = relationship("User", back_populates="comments")

class CampaignAssignment(Base):
    __tablename__ = "campaign_assignments"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    campaign_id: Mapped[int] = mapped_column(Integer, nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.telegram_id"), nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    assigned_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    
    user: Mapped["User"] = relationship("User", back_populates="assigned_campaigns")

class UserNotificationSettings(Base):
    __tablename__ = "user_notification_settings"
    
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.telegram_id"), primary_key=True)
    
    high_cr_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    high_cr_threshold: Mapped[float] = mapped_column(Float, default=10.0)
    
    campaign_drop_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    campaign_drop_threshold: Mapped[float] = mapped_column(Float, default=20.0)
    
    spend_limit_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    spend_limit_threshold: Mapped[float] = mapped_column(Float, default=80.0)
    
    daily_summary_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    daily_summary_time: Mapped[Optional[str]] = mapped_column(String(10), nullable=True, default="20:00")
    
    weekly_summary_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    weekly_summary_day: Mapped[Optional[str]] = mapped_column(String(10), nullable=True, default="monday")
    
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user: Mapped["User"] = relationship("User", back_populates="notification_settings")
