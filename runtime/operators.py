from enum import Enum, auto
from exceptions import NkRuntimeException
from runtime.values.nkint import NkInt

class OpTypes(Enum):
    # mirrors operators in tokenizer.tokens.TokenTypes
    SUB = auto()
    ADD = auto()
    DIV = auto()
    MULT = auto()
    EXPONENT = auto()
    MODULO = auto()
    XOR = auto()
    BW_AND = auto()
    BW_OR = auto()
    LOGICAL_AND = auto()
    LOGICAL_OR = auto()
    NEGATE = auto()
    SIZE = auto() 
    EQ = auto()
    NOT_EQ = auto()
    GREATER_EQ = auto()
    LESS_EQ = auto()
    LESS = auto()
    GREATER = auto()
    IN = auto()

def promote(lhs, rhs): 

    fam_union = lhs.FAMILY.union(rhs.FAMILY)
    if len(fam_union) < 1:
        raise NkRuntimeException(
            "PromoteError",
            f"invalid promote with types ({lhs}, {rhs})."
        )

    target = max(
        lhs.__class__,
        rhs.__class__,
        key=lambda t: t.RANK
    )
    
    lcast = (lhs if type(lhs) == target else target.cast(lhs))
    rcast = (rhs if type(rhs) == target else target.cast(rhs))

    return lcast, rcast

class BinaryEvaluator:

    def evaluate(optype, lhs, rhs):

        try:
            lhs, rhs = promote(lhs, rhs)

        except TypeError:
            raise TypeError(f"Cannot promote {lhs}, {rhs} for {optype}")

        method = getattr(lhs, optype.name.lower())

        return method(rhs)
        
