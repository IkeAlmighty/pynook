from dataclasses import dataclass

@dataclass
class Completion: pass

@dataclass
class ThrowCompletion(Completion):
    throw_value: NkScope

@dataclass 
class ContinueCompletion(Completion):
    pass

@dataclass
class ReturnCompletion(Completion):
    return_value: NkValue

@dataclass 
class NormalCompletion(Completion):
    pass
