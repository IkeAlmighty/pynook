from runtime.values.core import NkValue, NkId
from runtime.values.families import TypeFamily
from runtime.values.nkbool import NK_TRUE, NK_FALSE

class NkFloat(NkValue):

    TYPE_ID = NkId("1ce035b4-21e2-45ba-a1a6-13b9696f87de")
    FAMILY = { TypeFamily.NUMERIC, TypeFamily.STRING }
    RANK = 20

    @classmethod
    def cast(cls, nkvalue):
        return cls(float(nkvalue.value))

    def __init__(self, value):
        super().__init__()
        self.value = value

    def __repr__(self):
        return f"NkFloat('{self.value}')"

    def eq(self, rhs):
        if self.value == rhs.value:
            return NK_TRUE
        else:
            return NK_FALSE

    def add(self, rhs):
        return NkFloat(self.value + rhs.value)

    def less(self, rhs):
        if self.value < rhs.value:
            return NK_TRUE

        return NK_FALSE

    def greater(self, rhs):
        if self.value > rhs.value:
            return NK_TRUE

        return NK_FALSE
    


