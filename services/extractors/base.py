class BaseExtractor:

    def can_handle(self, url: str) -> bool:
        raise NotImplementedError

    def extract(self, url: str) -> str:
        raise NotImplementedError