from .auth import router as auth_router
from .vocabulary import router as vocab_router
from .learning import router as learning_router

__all__ = ["auth_router", "vocab_router", "learning_router"]
