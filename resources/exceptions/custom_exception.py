

class NoVerse(Exception):

    def __init__(self):
        super().__init__(message)
        self.message = 'No verse found'
        self.status_code = 404

    def to_dict(self):
        return {
            "error": self.message,
            "type": self.__class__.__name__,
            "status": self.status_code
        }

class VersionNotFound(Exception):

    def __init__(self, name: str, abbreviation: str):
        super().__init__(message)
        self.message = f'Version {name} ({abbreviation}) not found'
        self.status_code = 404

    def to_dict(self):
        return {
            "error": self.message,
            "type": self.__class__.__name__,
            "status": self.status_code
        }