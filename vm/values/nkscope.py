from vm.values.core import NkValue, NK_NONE
from vm.argument_binder import ArgumentBinder

class NkScope(NkValue):

    def __init__(self, name, parent=None): 
        self.name = name
        self.parent = parent
        self.user_members = {}
        self.reserved_members = {
            '__parent__': parent,
            '__name__': name,
            '__scope__': self,
            '__main__': self.main
            # 'root' is not included here, as it is not always assigned.
            # 'root' is still guarded in NkScope.assign
        }

    @property
    def members(self):
        all_members = self.user_members + self.reserved_members

    @property
    def main(self):
        scope = self

        if scope.parent is None:
            raise NkRuntimeException(
                exc_type='IllegalReference',
                message=f"Illegal reference to __main__ from the builtins scope",
                location=None
            )

        # __main__ is set to the child of the builtin scope 
        # (builtin scope has no parent).
        while scope.parent.parent is not None:
            scope = scope.parent

        return scope

    def resolve_local(self, name):
        if name == self.name: return self
        return self.members.get(name, NK_NONE)

    def resolve(self, name):
        scope = self
        while name not in scope.members:
            if scope.parent == None:
                raise NkRuntimeException(
                    type="UnknownMember",
                    message=f"{name} cannot be resolved"
                )
            
            scope = scope.parent

        return scope.members[name]

    def assign(self, name, value):
        if name == 'root' or name in self.reserved_members:
            raise NkRuntimeException(
                type="ReservedMemberAssignment",
                message=f"{name} is a reserved member and cannot be assigned a value."
            )

        else:
            self.user_members[name] = value

    def call(self, vm, body_def, params, args): 
        pass

        # create copy of self

        # bind arguments to copy

        # run body definition against copy
