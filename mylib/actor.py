"""Version 2 of MyActor — has _cleanup_cuda (the new method)."""

VERSION = 2


class MyActor:
    """Dummy actor to test dependency resolution."""

    def train(self):
        return f"train() from version {VERSION}"

    def _cleanup_cuda(self):
        """New method only present in version 2."""
        return f"_cleanup_cuda() from version {VERSION}"
