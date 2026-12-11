
# Nook Virtual Machine

### Birds Eye Design:
Every frame owns its operand stack, every successful function call produces exactly one runtime value, and every frame execution produces exactly one completion.

## Intruction Set
Instructions are the building block of the Virtual Machine.
They manipulate the stack and frame state.

### Load
### LoadMember
### LoadSlice
### Store
### StoreMember
### PushConst
### Pop
### CreateScope
### CreateFunction
### CreateArgument
### CreateSpreadArgument
### SpreadTerm
### Call
### CreateList
### CreateSet
### Jump
### JumpIfFalse
### Collect
### Return
### Leave
### Throw
### LoadLength
### Breakpoint
### 
### Subtract
### Add
### Divide
### Multiply
### Exponent
### Modulo
### Xor
### BwAnd
### BwOr
### And
### Or
### Equal
### NotEqual
### GreaterThanOrEqual
### LessThanOrEqual
### LessThan
### GreaterThan
### BinaryIn

## Frames
The Nook Virtual Machine is a stack of frames that dynamically grow and shrink
as instructions are executed.

A Frame has:
- an instruction set
- a container NkScope value
- a completion type

## FrameCompletions
Completions are applied at the end of each frame execution. 
They describe special endings for a frame's execution, but do not implement
that behavior.

### ThrowCompletion
### ReturnCompletion
### LeaveCompletion
### CollectCompletion
### NormalCompletion

## Error Handling
When an error occurs, the VirtualMachine will raise a NkRuntimeException,
which will exit the main execution loop and present and construct an error
message for the user to read. 

## Nook Runtime Values
The VirtualMachine works with Nook runtime values. These are created by instructions
and then manipulated by other parts of the virtual machine.

### NkScope
NkScopes are used as containers for other NkValues, and are callable. They can be created
with parameter definitions and body definitions. These definitions are instructions that
the Nook Virtual Machine executes against a copy of the NkScope when it is called. First
the parameter definition is called, and then the body definition.

CreateFunction creates a NkScope with a parameter definition and body definition without 
executing either immediately.

CreateScope creates a NkScope with just a body definition, and also immediately executes 
the NkScope's body definition.

If a NkScope is created with a native function passed in via `native_function`, then sub-
sequent calls to the NkScope will call the native function instead of executing the body 
definition.

All NkScopes have a parent NkScope, except for the first one created by the Nook Virtual
Machine. This parent NkScope is used for NkScope member resolution, so that children can 
access the members of their parent NkScopes.

### NkSet
### NkList
### NkInt
### NkFloat
### NkString
### NkBool
### NkNone
### NkArgument
### NkSpreadArgument
### NkId
### NkUnresolved
### NkUnbound

## Builtins
Builtins are python functions that are converted into callable Nook Scopes that can
participate in the main execution loop of the Virtual Machine.

## Debug Mode
The Breakpoint instruction pauses the Nook Virtual Machine and allows the user to enter
Nook code that is compiled into instructions on the fly and ran in it's own execution
frame with the current frame's scope as the execution frame's scope's parent.

A handy trick is to simply call `import('debug-file.nk')` if the user has some more 
complicated debugging to do. 
