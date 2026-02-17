"""Version 1 of MyActor — does NOT have _cleanup_cuda."""

VERSION = 1


class MyActor:
    """Dummy actor — old version without _cleanup_cuda."""

    def train(self):
        return f"train() from version {VERSION}"
