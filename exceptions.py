from debug.location import Location

class NkException(Exception):

    def __init__(self, exc_type, location, message=""):
        super().__init__(message)
        self.exc_type = exc_type
        self.location = location
        self.message = message

    def __repr__(self):
        return get_error_message()
        
    def get_error_message(self):
        with open(self.location.filepath) as f:
            source = f.readlines()

            err_msg = "\033[31m"
            err_msg += source[self.location.row] 
            err_msg += " " * self.location.col 
            err_msg += "^\n" + self.message
            err_msg += f"\nline {self.location.row}, column {self.location.col}"
            err_msg += "\033[0m"

            return err_msg

class NkRuntimeException(NkException):

    def __init__(self, exc_type, location, message=""):
        super().__init__(exc_type, location, message)

class CompilerException(NkException):

    def __init__(self, exc_type, location, message=""):
        super().__init__(exc_type, location, message)
