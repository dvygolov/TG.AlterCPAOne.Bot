# by ment0r_tg
from .main import main
import asyncio

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except Exception as e:
        from loguru import logger
        logger.exception(f"Fatal error: {e}")
