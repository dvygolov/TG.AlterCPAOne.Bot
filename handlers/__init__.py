# by ment0r_tg

from .start import router as start_router
from .admin import router as admin_router
from .filters import router as filters_router
from .tracker import router as tracker_router
from .stats import router as stats_router

__all__ = [
    "start_router",
    "admin_router",
    "filters_router",
    "tracker_router",
    "stats_router"
]
