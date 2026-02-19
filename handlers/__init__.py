# by ment0r_tg

from .start import router as start_router
from .admin import router as admin_router
from .filters import router as filters_router
from .tracker import router as tracker_router
from .stats import router as stats_router
from .analytics import router as analytics_router
from .templates import router as templates_router
from .comments import router as comments_router
from .assignments import router as assignments_router
from .alerts import router as alerts_router
from .automation import router as automation_router

__all__ = [
    "start_router",
    "admin_router",
    "filters_router",
    "tracker_router",
    "stats_router",
    "analytics_router",
    "templates_router",
    "comments_router",
    "assignments_router",
    "alerts_router",
    "automation_router"
]
