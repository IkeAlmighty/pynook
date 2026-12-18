from vm import instructions
from vm.frames import Frame
from completions import *

class VirtualMachine:

    def __init__(self):
        self.frames = []

    @property
    def frame(self):
        if len(self.frames) == 0: 
            raise Exception(
                "Cannot access empty frame stack."
            )

        return self.frames[-1]

    @property 
    def scope(self):
        return self.frame.scope

    def execute(self, scope, definition):

        # create a new frame:
        frame = Frame(scope, definition)
        self.frames.append(frame)

        try:
            instructions = definition.instructions

            while frame.ip < len(instructions) and isinstance(frame.completion, NormalCompletion):

                # get the current instruction
                instruction = instructions[frame.ip]

                # increment instruction pointer so that the JUMPIFFALSE
                # works correctly
                frame.ip += 1

                # dispatch instruction
                try:
                    self.dispatch(instruction)

                except NkRuntimeException as exc:
                    # converts the exception to a NkScope object:
                    frame.completion = ThrowCompletion(
                        exceptions.create_nk_exception(exc)
                    )


        except Exception:
            # python exception, pop the frame so REPL can continue
            # and then raise:
            self.frames.pop()
            raise
                
        return self.cleanup_frame()

    def cleanup_frame(self):

        departing_frame = self.frame

        # promote shadowed variables:
        for user_member in departing_frame.scope.user_members:
            departing_frame.scope.promote_if_shadowing(user_member)

        completion = departing_frame.completion
        
        self.frames.pop()

        if not self.frames or isinstance(completion, NormalCompletion):
            return completion

        incoming_frame = self.frame

        # if the completion is not valid for this frame, then
        # set the completion and return:
        if not isinstance(completion, tuple(incoming_frame.consumable_completions)):
            incoming_frame.completion = completion

        else:
            self.frame.completion = completion
            if isinstance(completion, ReturnCompletion):
                self.frame.stack.append(completion.return_value)

        return completion

    def dispatch(self, instruction):
        inst_lookup = {
            Load: instructions.Load,
            LoadMember: instructions.LoadMember,
            LoadSlice: instructions.LoadSlice,
            Store: instructions.Store,
            StoreMember: instructions.StoreMember,
            PushConst: instructions.PushConst,
            Pop: instructions.Pop,
            CreateScope: instructions.CreateScope,
            CreateFunction: instructions.CreateFunction,
            CreateArgument: instructions.CreateArgument,
            CreateSpreadArgument: instructions.CreateSpreadArgument,
            SpreadTerm: instructions.SpreadTerm,
            Call: instructions.Call,
            CreateList: instructions.CreateList,
            CreateSet: instructions.CreateSet,
            Jump: instructions.Jump,
            JumpIfFalse: instructions.JumpIfFalse,
            Collect: instructions.Collect,
            Return: instructions.Return,
            Leave: instructions.Leave,
            Throw: instructions.Throw,
            LoadLength: instructions.LoadLength,
            Breakpoint: instructions.Breakpoint,
            Subtract: instructions.Subtract,
            Add: instructions.Add,
            Divide: instructions.Divide,
            Multiply: instructions.Multiply,
            Exponent: instructions.Exponent,
            Modulo: instructions.Modulo,
            Xor: instructions.Xor,
            BwAnd: instructions.BwAnd,
            BwOr: instructions.BwOr,
            And: instructions.And,
            Or: instructions.Or,
            Equal: instructions.Equal,
            NotEqual: instructions.NotEqual,
            GreaterThanOrEqual: instructions.GreaterThanOrEqual,
            LessThanOrEqual: instructions.LessThanOrEqual,
            LessThan: instructions.LessThan,
            GreaterThan: instructions.GreaterThan,
            BinaryIn: instructions.BinaryIn
        }

        function = inst_lookup[type(instruction)]
        function(self, instruction)
