from dataclasses import dataclass
from runtime.values.families import TypeFamily
from runtime.values.core import NkValue, NkId
from runtime.values.nkbool import NK_FALSE, NK_TRUE

class NkString(NkValue):

    TYPE_ID = NkId("3ef3cea1-608c-4487-8ceb-ebd362f6c4f3")
    RANK = 50
    FAMILY = { TypeFamily.STRING }

    @classmethod
    def cast(cls, nkvalue):
        return NkString(str(nkvalue.value))

    def __init__(self, value):
        self.value = value

    def __repr__(self):
        return f"NkString('{self.value}')"

    def eq(self, rhs):
        if self.value == rhs.value:
            return NK_TRUE

        return NK_FALSE


    
