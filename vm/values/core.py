from dataclasses import dataclass

@dataclass
class NkValue: pass

@dataclass
class NkNone(NkValue): pass

NK_NONE = NkNone()
