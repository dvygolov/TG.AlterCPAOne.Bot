# by ment0r_tg

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy import Integer, String, Text, DateTime, Boolean, BigInteger, Float
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import select

from ..database.models import Base
from ..api import FilterAPI, TrackerAPI
from loguru import logger


class AutomationRule(Base):
    __tablename__ = "automation_rules"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    rule_type: Mapped[str] = mapped_column(String(50), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[int] = mapped_column(BigInteger, nullable=False)
    
    condition_metric: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    condition_operator: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    condition_value: Mapped[Optional[Float]] = mapped_column(Float, nullable=True)
    
    action_type: Mapped[str] = mapped_column(String(50), nullable=False)
    action_params: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    campaign_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_triggered: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    trigger_count: Mapped[int] = mapped_column(Integer, default=0)


class ScheduledTask(Base):
    __tablename__ = "scheduled_tasks"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[int] = mapped_column(BigInteger, nullable=False)
    
    schedule_time: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    schedule_days: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    action_type: Mapped[str] = mapped_column(String(50), nullable=False)
    action_params: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    campaign_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_run: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    next_run: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class AutomationService:
    
    def __init__(self, db, filter_api: FilterAPI):
        self.db = db
        self.filter_api = filter_api
    
    async def create_auto_block_rule(
        self,
        name: str,
        user_id: int,
        campaign_id: Optional[int],
        metric: str,
        operator: str,
        threshold: float
    ) -> AutomationRule:
        async with self.db.get_session() as session:
            rule = AutomationRule(
                name=name,
                rule_type="auto_block",
                created_by=user_id,
                condition_metric=metric,
                condition_operator=operator,
                condition_value=threshold,
                action_type="block_ip",
                campaign_id=campaign_id
            )
            session.add(rule)
            await session.commit()
            await session.refresh(rule)
            return rule
    
    async def create_schedule_task(
        self,
        name: str,
        user_id: int,
        task_type: str,
        schedule_time: str,
        schedule_days: Optional[str],
        action_type: str,
        action_params: Optional[str],
        campaign_id: Optional[int] = None
    ) -> ScheduledTask:
        async with self.db.get_session() as session:
            task = ScheduledTask(
                name=name,
                task_type=task_type,
                created_by=user_id,
                schedule_time=schedule_time,
                schedule_days=schedule_days,
                action_type=action_type,
                action_params=action_params,
                campaign_id=campaign_id
            )
            session.add(task)
            await session.commit()
            await session.refresh(task)
            return task
    
    async def check_and_execute_rules(self, campaign_id: int, stats: Dict[str, Any]):
        async with self.db.get_session() as session:
            from sqlalchemy import select
            query = select(AutomationRule).where(
                AutomationRule.enabled == True,
                AutomationRule.campaign_id == campaign_id
            )
            result = await session.execute(query)
            rules = list(result.scalars().all())
            
            for rule in rules:
                if await self._check_condition(rule, stats):
                    await self._execute_action(rule)
                    rule.last_triggered = datetime.utcnow()
                    rule.trigger_count += 1
                    await session.commit()
    
    async def _check_condition(self, rule: AutomationRule, stats: Dict[str, Any]) -> bool:
        metric_value = stats.get(rule.condition_metric, 0)
        threshold = rule.condition_value
        
        if rule.condition_operator == "<":
            return metric_value < threshold
        elif rule.condition_operator == ">":
            return metric_value > threshold
        elif rule.condition_operator == "<=":
            return metric_value <= threshold
        elif rule.condition_operator == ">=":
            return metric_value >= threshold
        elif rule.condition_operator == "==":
            return abs(metric_value - threshold) < 0.01
        
        return False
    
    async def _execute_action(self, rule: AutomationRule):
        if rule.action_type == "block_ip":
            logger.info(f"Auto-blocking IP for rule {rule.id}")
        elif rule.action_type == "change_mode":
            if rule.campaign_id:
                mode = int(rule.action_params) if rule.action_params else 1
                await self.filter_api.set_campaign(uid=rule.campaign_id, mode=mode)
                logger.info(f"Changed campaign {rule.campaign_id} mode to {mode}")
    
    async def list_rules(self, user_id: Optional[int] = None) -> List[AutomationRule]:
        async with self.db.get_session() as session:
            from sqlalchemy import select
            query = select(AutomationRule)
            if user_id:
                query = query.where(AutomationRule.created_by == user_id)
            result = await session.execute(query)
            return list(result.scalars().all())
    
    async def list_tasks(self, user_id: Optional[int] = None) -> List[ScheduledTask]:
        async with self.db.get_session() as session:
            from sqlalchemy import select
            query = select(ScheduledTask)
            if user_id:
                query = query.where(ScheduledTask.created_by == user_id)
            result = await session.execute(query)
            return list(result.scalars().all())
