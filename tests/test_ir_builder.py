import unittest
from pprint import pprint
from ir.builder import IRBuilder
from ir.instructions import *
from ir.serializer import IRSerializer
from nast.nodes import *
from debug.location import Location

l = Location(pos=0, row=0, col=0, filepath=None) 

class TestIRBuilder(unittest.TestCase):

    def setUp(self):
        self.builder = IRBuilder()

    def test___emit_load(self):
        # test on single identifier node
        ast = Identifier("test", l)
        definition = self.builder.build(ast)
        self.assertEqual(len(definition.instructions), 1)
        self.assertEqual(definition.instructions[0].name, "test")
        self.assertEqual(type(definition.instructions[0]), Load)

        # test on a member chain:
        self.builder = IRBuilder()
        ast = Member(
            target=Identifier("test", l),
            name=Identifier("member_test", l),
            location=l
        )

        definition = self.builder.build(ast)
        #TODO: write assert test
        
    def test___emit_store(self):
        # test on single identifier node
        ast = Assignment(
            target=Member(
                target=Identifier("member_name", l),
                name=Identifier("owner_name", l),
                location=l
            ),
            value=Identifier("test_value", l),
            location=l
        )

        definition = self.builder.build(ast)
        # TODO: write assert test
        
    def test_visit_Scope(self):
        ast = Scope(
            Block(
                [
                    String("hello", l),
                    String("world", l),
                    String("!!!!", l),
                ], l
            ), l
        )

        # TODO:


    def test_visit_Block(self):
        pass
        
    def test_visit_Set(self):
        pass

    def test_visit_Leave(self):
        pass

    def test_visit_Continue(self):
        pass

    def test_visit_Collect(self):
        pass

    def test_visit_Return(self):
        pass

    def test_visit_Ignore(self):
        pass

    def test_visit_Identifier(self):
        pass

    def test_visit_Catch(self):
        pass

    def test_visit_Throw(self):
        pass

    def test_visit_TryCatch(self):
        pass

    def test_visit_Parameters(self):
        pass

    def test_visit_Parameter(self):
        pass

    def test_visit_RestParameter(self):
        pass

    def test_visit_DefineFunction(self):
        pass

    def test_visit_Assignment(self):
        pass
        
    def test_visit_Member(self):
        pass

    def test_visit_AssignmentBatch(self):
        pass

    def test_visit_While(self):
        pass

    def test_visit_For(self):
        pass

    def test_visit_ForIn(self):
        pass

    def test_visit_If(self):
        node = If(
            condition=Boolean(False, l),
            then_scope=Scope(Block([String("hello", l)], l), l),
            elifs=[
                If(Boolean(False, l), Scope(Block([String("a", l)], l), l), [], None, l), 
                If(Boolean(False, l), Scope(Block([String("b", l)], l), l), [], None, l), 
                If(Boolean(False, l), Scope(Block([String("c", l)], l), l), [], None, l)
            ],
            else_scope=None,
            location=l
        )

        result = self.builder.build(node)

    def test_visit_Switch(self):
        pass

    def test_visit_Case(self):
        pass

    def test_visit_Default(self):
        pass

    def test_visit_SpreadTerm(self):
        pass

    def test_visit_BinaryOperation(self):
        pass

    def test_visit_Arguments(self):
        pass

    def test_visit_Call(self):
        pass

    def test_visit_Subscript(self):
        pass

    def test_visit_SpreadArgs(self):
        pass

    def test_visit_Integer(self):
        pass

    def test_visit_Float(self):
        pass

    def test_visit_String(self):
        pass

    def test_visit_Boolean(self):
        pass

    def test_visit_Hexadecimal(self):
        pass

    def test_visit_BinaryNumber(self):
        pass

    def test_visit_NullValue(self):
        pass

    def test_visit_NoneValue(self):
        pass
