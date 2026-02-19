# by ment0r_tg

from typing import Dict, Any, List, Optional
from sqlalchemy import Integer, String, Text, DateTime, BigInteger
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from sqlalchemy import select

from ..database.models import Base


class CampaignTemplate(Base):
    __tablename__ = "campaign_templates"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[int] = mapped_column(BigInteger, nullable=False)
    
    domain: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    geo: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    black: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    white: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mode: Mapped[int] = mapped_column(Integer, default=0)
    mblack: Mapped[int] = mapped_column(Integer, default=0)
    mwhite: Mapped[int] = mapped_column(Integer, default=0)
    mobile: Mapped[int] = mapped_column(Integer, default=0)
    proto: Mapped[int] = mapped_column(Integer, default=0)
    os: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    browser: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'domain': self.domain,
            'geo': self.geo.split(',') if self.geo else [],
            'black': self.black,
            'white': self.white,
            'mode': self.mode,
            'mblack': self.mblack,
            'mwhite': self.mwhite,
            'mobile': self.mobile,
            'proto': self.proto,
            'os': [int(x) for x in self.os.split(',')] if self.os else [],
            'browser': [int(x) for x in self.browser.split(',')] if self.browser else [],
        }


class TemplateService:
    
    def __init__(self, db):
        self.db = db
    
    async def create_template(
        self,
        name: str,
        created_by: int,
        template_data: Dict[str, Any],
        description: Optional[str] = None
    ) -> CampaignTemplate:
        async with self.db.get_session() as session:
            template = CampaignTemplate(
                name=name,
                description=description,
                created_by=created_by,
                domain=template_data.get('domain'),
                geo=','.join(template_data.get('geo', [])),
                black=template_data.get('black'),
                white=template_data.get('white'),
                mode=template_data.get('mode', 0),
                mblack=template_data.get('mblack', 0),
                mwhite=template_data.get('mwhite', 0),
                mobile=template_data.get('mobile', 0),
                proto=template_data.get('proto', 0),
                os=','.join(str(x) for x in template_data.get('os', [])),
                browser=','.join(str(x) for x in template_data.get('browser', []))
            )
            session.add(template)
            await session.commit()
            await session.refresh(template)
            return template
    
    async def get_template(self, template_id: int) -> Optional[CampaignTemplate]:
        async with self.db.get_session() as session:
            return await session.get(CampaignTemplate, template_id)
    
    async def list_templates(self, user_id: Optional[int] = None) -> List[CampaignTemplate]:
        async with self.db.get_session() as session:
            from sqlalchemy import select
            query = select(CampaignTemplate)
            if user_id:
                query = query.where(CampaignTemplate.created_by == user_id)
            result = await session.execute(query)
            return list(result.scalars().all())
    
    async def delete_template(self, template_id: int, user_id: int) -> bool:
        async with self.db.get_session() as session:
            template = await session.get(CampaignTemplate, template_id)
            if not template:
                return False
            if template.created_by != user_id:
                return False
            await session.delete(template)
            await session.commit()
            return True
    
    async def apply_template(self, template_id: int) -> Dict[str, Any]:
        template = await self.get_template(template_id)
        if not template:
            return {}
        return template.to_dict()
