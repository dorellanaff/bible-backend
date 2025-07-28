

class NoVersicule(Exception):

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
        self.status_code = 404

    def to_dict(self):
        return {
            "error": self.message,
            "type": self.__class__.__name__,
            "status": self.status_code
        }