from ir.definitions import ScopeDefinition, Constant
import ir.instructions as ir
import nast.nodes as ast

RETURN_DEST = "return_dest"
LEAVE_DEST = "leave_dest"
CONTINUE_DEST = "continue_dest"
COLLECT_DEST = "collect_dest"
THROW_DEST = "throw_dest"

PROMOTE_SHADOWS = "promote_shadows"

temp_id = 0
def next_temp_id():
    global temp_id
    temp_id += 1
    return temp_id

class IRBuilder:

    def __init__(self):
        # ends build flattened with a length of 1, used 
        # to simplify instruction length math per scope 
        # definition:
        self.definition_stack = [ScopeDefinition()]

        # some helpful stacks:
        self.switch_expr_stack = []

        # scope types annotations:
        self.control_types_stack = [[]]

        self.name_hints = []

    def build(self, ast):
        self.dispatch(ast)
        return self.definition_stack[0]

    @property
    def curr_definition(self):
        return self.definition_stack[-1]

    @property
    def curr_switch_expr(self):
        if len(self.switch_expr_stack) == 0:
            raise Exception("switch context stack is empty")

        return self.switch_expr_stack[-1]

    @property
    def curr_inst_length(self):
        return len(self.curr_definition.instructions)

    @property
    def control_types(self):
        if len(self.control_types_stack) == 0:
            raise Exception("scope types stack is empty, cannot access")

        return self.control_types_stack[-1] 

    @property
    def name_hint(self):
        if len(self.name_hints) == 0:
            return None

        return self.name_hints[-1]

    def emit(self, instruction):
        self.curr_definition.instructions.append(instruction)

    def dispatch(self, node):
        method_name = f"visit_{node.__class__.__name__}"
        method = getattr(self, method_name)
        return method(node)

    ######################################################
    ##                 VISITOR HELPERS                  ##
    ######################################################

    def __emit_load(self, node): 
        if isinstance(node, ast.Identifier):
            self.emit(
                ir.Load(name=node.value, location=node.location)
            )

        elif isinstance(node, ast.Member):
            self.__emit_load(node.target)

            self.emit(
                ir.PushConst(
                    value=ir.Constant(
                        type_name="string", 
                        value=node.name.value
                    ),
                    location=node.location
                )
            )

            self.emit(
                ir.LoadMember(node.location)
            )
            
        elif isinstance(node, ast.Subscript):
            expr = self.dispatch(node.expr)

            if node.is_slice:

                if node.start:
                    self.dispatch(node.start)
                else:
                    self.emit(
                        ir.PushConst(
                            value=ir.Constant(
                                type_name="none", 
                                value=None
                            ),
                            location=node.location
                        )
                    )

                if node.end:
                    self.dispatch(node.end)
                else: 
                    self.emit(
                        ir.PushConst(
                            value=ir.Constant(
                                type_name="none", 
                                value=None
                            ),
                            location=node.location
                        )
                    )

                self.emit(
                    ir.LoadSlice(location=node.location)
                )

            else:
                self.__emit_load(node.start)
                self.emit(
                    ir.LoadMember(location=node.location)
                )

        else: # expressions and calls
            self.dispatch(node)

    def __emit_store(self, node):
        if isinstance(node, ast.Identifier):
            self.emit(
                ir.Store(name=node.value, location=node.location)
            )

        elif isinstance(node, ast.Member):
            self.__emit_load(node.target)

            self.emit(
                ir.PushConst(
                    value=ir.Constant(
                        type_name="string",
                        value=node.name.value
                    ),
                    location=node.location
                )
            )

            self.emit(
                ir.StoreMember(location=node.location)
            )

        elif isinstance(node, ast.Subscript):
            if node.is_slice:
                raise NotImplementedError()
            else:
                # owner on the stack:
                self.__emit_load(node.expr)

                # key on the stack:
                self.dispatch(node.start)

                # emit StoreMember:
                self.emit(
                    ir.StoreMember(location=node.location)
                )
                
        else: 
            raise Exception(f"Invalid Store target {node}")

    #####################################################
    ##                 VISITOR METHODS                 ##
    #####################################################

    def visit_File(self, node):
        self.control_types_stack.append([
            COLLECT_DEST, 
            RETURN_DEST, 
            LEAVE_DEST,
        ])

        # file is really just a wrapper for scope, that adds
        # control type hints for the file scope definition
        self.visit_Scope(node)

        self.control_types_stack.pop()
        
    def visit_Scope(self, node):
        definition = ScopeDefinition(
            control_types=self.control_types
        )

        self.definition_stack.append(definition)
        self.dispatch(node.block)
        self.definition_stack.pop()

        self.emit(
            ir.CreateScope(
                definition=definition, 
                name_hint=self.name_hint, 
                location=node.location
            )
        )

    def visit_Block(self, node):
        for statement in node.statements:
            self.dispatch(statement)
    
    def visit_List(self, node):
        for item in node.items:
            self.dispatch(item)

        self.emit(
            ir.CreateList(
                length=len(node.items), 
                location=node.location
            )
        )

    def visit_Set(self, node):
        for item in node.items:
            self.dispatch(item)

        self.emit(
            ir.CreateSet(
                length=len(node.items),
                location=node.location
            )
        )

    def visit_Leave(self, node):
        self.emit(ir.Leave(location=node.location))

    def visit_Continue(self, node):
        self.emit(ir.Continue(location=node.location))

    def visit_Collect(self, node):
        if node.child:
            self.dispatch(node.child)
        else:
            self.emit(
                ir.PushConst(
                    value=ir.Constant("collectall", None),
                    location=node.location
                )
            )

        self.emit(ir.Collect(location=node.location))

    def visit_Return(self, node):
        if node.child:
            self.dispatch(node.child)
        else:
            self.emit(
                ir.PushConst(
                    value=ir.Constant("none", None),
                    location=node.location
                )
            )

        self.emit(ir.Return(location=node.location))

    def visit_Ignore(self, node):
        raise NotImplementedError()

    def visit_Identifier(self, node):
        self.__emit_load(node)

    def visit_Catch(self, node):
        catch_definition = ScopeDefinition(
            control_types=[
                RETURN_DEST, 
                COLLECT_DEST, 
                LEAVE_DEST, 
                PROMOTE_SHADOWS
            ]
        )

        # TODO: the catch identifier needs to be treated
        # like a function parameter, instead of another random member,
        # that way it doesn't get auto promoted if it shadows 
        # something. TODO (runtime/values): parameters need to be 
        # ignored in shadow promotion

        self.definition_stack.append(catch_definition)

        # bind the identifier to the throw value
        # (throw completions put the value on the stack)
        self.emit(
            ir.Store(
                name=node.identifier.value, 
                location=node.location
            )
        )

        self.dispatch(node.scope.block)
        self.definition_stack.pop()

        self.emit(
            ir.CreateScope(
                definition=catch_definition,
                location=node.location
            )
        )

    def visit_Throw(self, node):
        self.dispatch(node.expr) 
        self.emit(ir.Throw(location=node.location))

    def visit_TryCatch(self, node):
        
        # this container is does not finish any completions
        # except the a throw completion (and a normal completion)
        container_definition = ScopeDefinition(
            control_types=[THROW_DEST, PROMOTE_SHADOWS]
        )

        self.definition_stack.append(container_definition)
        
        # push control types for the try scope:
        self.control_types_stack.append([
            RETURN_DEST, 
            COLLECT_DEST, 
            LEAVE_DEST, 
            PROMOTE_SHADOWS
        ])

        # dispatch the try scope:
        self.dispatch(node.try_scope)
        self.emit(ir.Pop(location=node.location)) # pop the try scope from the stack 

        # pop try scope control types:
        self.control_types_stack.pop()
        
        if node.catch:
            # ThrowCompletion will skip the instruction pointer
            # over this jump, allowing catch to run:
            catch_jump = ir.Jump(target=None, location=node.location)
            self.emit(catch_jump)

            self.dispatch(node.catch)
            self.emit(ir.Pop(location=node.location)) # pop catch scope from stack
        
            # backpatch:
            catch_jump.target = self.curr_inst_length

        if node.finally_scope:
            # push the control types for the finally scope:
            self.control_types_stack.append([
                RETURN_DEST, 
                COLLECT_DEST, 
                LEAVE_DEST, 
                PROMOTE_SHADOWS
            ])

            # dispatch finally scope:
            self.dispatch(node.finally_scope)
            self.emit(ir.Pop(location=node.location)) # pop finally scope from the stack

            # pop finally_scope control types:
            self.control_types_stack.pop()

        # pop the container definition
        self.definition_stack.pop()

        self.emit(
            ir.CreateScope(
                definition=container_definition, 
                location=node.location
            )
        )
        self.emit(ir.Pop(location=node.location))

    def visit_Parameters(self, node):
        parameter_definition = ScopeDefinition()
        
        self.definition_stack.append(parameter_definition)

        for parameter in node.parameters:
            self.dispatch(parameter)

        self.definition_stack.pop()

        return parameter_definition

    def visit_Parameter(self, node):
        if node.default:
            self.dispatch(node.default)
        else:
            self.emit(
                ir.PushConst(
                    value=ir.Constant(
                        type_name="unbound",
                        value=None
                    ),
                    location=node.location
                )
            )

        self.emit(
            ir.Store(
                name=node.identifier.value, 
                location=node.location
            )
        )

    def visit_RestParameter(self, node):
        raise NotImplementedError()

    def visit_DefineFunction(self, node):
        body_definition = ScopeDefinition(
            control_types=[RETURN_DEST, LEAVE_DEST, COLLECT_DEST]
        )

        self.definition_stack.append(body_definition)

        self.dispatch(node.scope.block)
        self.definition_stack.pop()

        parameter_definition = self.dispatch(node.parameters)

        self.emit(
            ir.CreateFunction(
                body_definition=body_definition,
                parameter_definition=parameter_definition,
                name_hint=self.name_hint,
                location=node.location
            )
        )
        
    def visit_Assignment(self, node):
        def get_name(target):
            if isinstance(target, ast.Identifier):
                return target.value

            elif isinstance(target, ast.Member):
                return target.name.value

            elif isinstance(target, ast.Subscript):
                return get_name(target.expr)

            return None

        name_hint = get_name(node.target)

        self.name_hints.append(name_hint)
        self.dispatch(node.value)
        self.name_hints.pop()

        self.__emit_store(node.target)
        
    def visit_Member(self, node):
        self.__emit_load(node)

    def visit_AssignmentBatch(self, node):
        for assignment in node.assignments:
            self.dispatch(assignment)

    def visit_While(self, node):

        start_jump = ir.Jump(
            target = self.curr_inst_length,
            location=node.location
        )

        end_jump = ir.JumpIfFalse(target=None, location=node.location)

        self.dispatch(node.expr)
        self.emit(end_jump)

        self.control_types_stack.append([CONTINUE_DEST, LEAVE_DEST, PROMOTE_SHADOWS])
        self.dispatch(node.scope)
        self.control_types_stack.pop()

        self.emit(start_jump)
        
        end_jump.target = self.curr_inst_length

    def visit_For(self, node):

        self.dispatch(node.init)

        loop_start = self.curr_inst_length

        self.dispatch(node.condition)

        end_jump = ir.JumpIfFalse(target=None, location=node.location)
        self.emit(end_jump)

        self.control_types_stack.append([CONTINUE_DEST, LEAVE_DEST, PROMOTE_SHADOWS])

        self.dispatch(node.scope)
        self.dispatch(node.update)

        self.emit(
            ir.Jump(
                target=loop_start, 
                location=node.location
            )
        )

        end_jump.target = self.curr_inst_length

        self.control_types_stack.pop()

    def visit_ForIn(self, node):
        # create identifer nodes for the iterable and index:
        iterable_id = ast.Identifier(
            value=f"__iterable{next_temp_id()}__",
            location=node.location
        )

        index_id = ast.Identifier(
            value=f"__index{next_temp_id()}__",
            location=node.location
        )

        # dispatch the value of the iterable:
        self.dispatch(node.iterable)

        # store that value in the __iterable__ identifier:
        self.__emit_store(iterable_id)

        # load the initial index value:
        self.emit(
            ir.PushConst(
                value=ir.Constant(
                    type_name="int",
                    value="0"
                ),
                location=node.location
            )
        )

        # store the index variable:
        self.__emit_store(index_id)
        
        # mark the beginning of the loop:
        start_jump = ir.Jump(
            target = self.curr_inst_length,
            location=node.location
        )

        # load the iterable:
        self.__emit_load(iterable_id)

        # load the length of the iterable:
        self.emit(ir.LoadLength(location=node.location))

        # load the index:
        self.__emit_load(index_id)

        # load bool for len(iterable) > index
        self.emit(ir.GreaterThan(location=node.location))

        # jump to end if bool is false 
        end_jump = ir.JumpIfFalse(
            target=None, 
            location=node.location
        )
        self.emit(end_jump)

        # load the current element:
        self.__emit_load(iterable_id)
        self.__emit_load(index_id)
        self.emit(ir.LoadMember(location=node.location))

        # store current element in identifier:
        self.__emit_store(node.identifier)

        # dispatch the scope:
        self.control_types_stack.append([CONTINUE_DEST, LEAVE_DEST, PROMOTE_SHADOWS])
        self.dispatch(node.scope)

        # increment index + 1:
        self.__emit_load(index_id)
        self.emit(
            ir.PushConst(
                value=ir.Constant(
                    type_name="int",
                    value="1"
                ),
                location=node.location
            )
        )
        self.emit(ir.Add(location=node.location))

        # store the incremented index:
        self.__emit_store(index_id)
        
        # jump to start:
        self.emit(start_jump)

        # backpatch end:
        end_jump.target=self.curr_inst_length
        
    def visit_If(self, node):
        branches = [(node.condition, node.then_scope)]

        # mark control types for all following if, else, and elif scopes: 
        self.control_types_stack.append([LEAVE_DEST, RETURN_DEST, PROMOTE_SHADOWS])

        for elif_node in node.elifs:
            branches.append((elif_node.condition, elif_node.then_scope))

        end_jumps = []
        for condition, scope in branches:
            self.dispatch(condition)

            skip_branch = ir.JumpIfFalse(
                target=None, 
                location=node.location
            )
            self.emit(skip_branch)

            self.dispatch(scope)

            end_jump = ir.Jump(target=None, location=node.location)
            self.emit(end_jump)
            end_jumps.append(end_jump)

            skip_branch.target = self.curr_inst_length

        if node.else_scope:
            self.dispatch(node.else_scope)

        # pop the control types used for previously processed scopes:
        self.control_types_stack.pop()

        for jump in end_jumps:
            jump.target = self.curr_inst_length

    def visit_Switch(self, node):

        # store the expr node in the switch expression stack
        # so case statements can recreate it's value
        # later (allows expr to be evaluated per each
        # case):
        self.switch_expr_stack.append(node.expr)

        # dispatch the scope with correct control types:
        self.control_types_stack.append([COLLECT_DEST])

        self.dispatch(node.scope)

        self.control_types_stack.pop()
        self.switch_expr_stack.pop()

    def visit_Case(self, node):
        self.dispatch(node.literal)
        self.dispatch(self.curr_switch_expr)

        self.emit(ir.Equal(location=node.location))
        
        jump = ir.JumpIfFalse(target=None, location=node.location)
        self.emit(jump)

        # all child scopes can return control flow to a case scope:
        self.control_types_stack.append([LEAVE_DEST, COLLECT_DEST, RETURN_DEST])

        self.dispatch(node.scope)

        self.control_types_stack.pop()

        jump.target = self.curr_inst_length

    def visit_Default(self, node):
        self.control_types_stack.append([LEAVE_DEST, COLLECT_DEST, RETURN_DEST])
        self.dispatch(node.scope)
        self.control_types_stack.pop()

    def visit_SpreadTerm(self, node):
        self.dispatch(node.expr)
        self.emit(ir.SpreadTerm(location=node.location))

    def visit_BinaryOperation(self, node):
        self.dispatch(node.left)
        self.dispatch(node.right)
        token_type_str = node.op_token.type.name
        op_inst_lookup = {
            "SUB": ir.Subtract,
            "ADD": ir.Add,
            "DIV": ir.Divide,
            "MULT": ir.Multiply,
            "EXPONENT": ir.Exponent,
            "MODULO": ir.Modulo,
            "XOR": ir.Xor,
            "BW_AND": ir.BwAnd,
            "BW_OR": ir.BwOr,
            "AND": ir.And,
            "OR": ir.Or,
            "EQ": ir.Equal,
            "NOT_EQ": ir.NotEqual,
            "GREATER_EQ": ir.GreaterThanOrEqual,
            "LESS_EQ": ir.LessThanOrEqual,
            "LESS": ir.LessThan,
            "GREATER": ir.GreaterThan,
            "KW_IN": ir.BinaryIn,
        }
        self.emit(
            op_inst_lookup[token_type_str](location=node.location)
        )

    def visit_Call(self, node):
        self.dispatch(node.arguments)
        self.__emit_load(node.expr)
        self.emit(ir.Call(location=node.location))

    def visit_Arguments(self, node):
        for argument in node.arguments:
            self.dispatch(argument)

        self.emit(
            ir.CreateList(
                length=len(node.arguments), 
                location=node.location
            )
        )

    def visit_Argument(self, node):
        self.dispatch(node.expr)
        bind_to_value = None
        if node.bind_to: bind_to_value = node.bind_to.value
        self.emit(
            ir.CreateArgument(
                bind_to=bind_to_value,
                location=node.location
            )
        )

    def visit_SpreadArgument(self, node):
        self.dispatch(node.expr)
        self.emit(
            ir.CreateSpreadArgument(
                location=node.location
            )
        )

    def visit_Subscript(self, node):
        self.__emit_load(node)

    def visit_Integer(self, node):
        self.emit(
            ir.PushConst(
                value=ir.Constant(
                    type_name="int",
                    value=node.value
                ),
                location=node.location
            )
        )

    def visit_Float(self, node):
        self.emit(
            ir.PushConst(
                value=ir.Constant(
                    type_name="float",
                    value=node.value
                ),
                location=node.location
            )
        )

    def visit_String(self, node):
        self.emit(
            ir.PushConst(
                value=ir.Constant(
                    type_name="string",
                    value=node.value
                ),
                location=node.location
            )
        )

    def visit_Boolean(self, node):
        self.emit(
            ir.PushConst(
                value=ir.Constant(
                    type_name="boolean",
                    value=node.value
                ),
                location=node.location
            )
        )

    def visit_Hexadecimal(self, node):
        self.emit(
            ir.PushConst(
                value=ir.Constant(
                    type_name="hexadecimal",
                    value=int(node.value, 16)
                ),
                location=node.location
            )
        )

    def visit_BinaryNumber(self, node):
        self.emit(
            ir.PushConst(
                value=ir.Constant(
                    type_name="binary",
                    value=int(node.value, 2)
                ),
                location=node.location
            )
        )

    def visit_NullValue(self, node):
        self.emit(
            ir.PushConst(
                value=ir.Constant(
                    type_name="null",
                    value=None
                ),
                location=node.location
            )
        )

    def visit_NoneValue(self, node):
        self.emit(
            ir.PushConst(
                value=ir.Constant(
                    type_name="none",
                    value=None
                ),
                location=node.location
            )
        )
