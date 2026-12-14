from vm.completions import NormalCompletion

class Frame:

    def __init__(self, scope, definition):
        self.scope = scope
        self.definition = definition
        self.ip = 0

        self.stack = []

        self.completion = NormalCompletion()


