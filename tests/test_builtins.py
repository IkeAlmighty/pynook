import unittest
import time
from ir.builder import IRBuilder
from vm.interpreter import VirtualMachine
from tokenizer import Tokenizer
from parser import Parser
from runtime.values import *
from runtime.builtins import inject_builtins

class TestBuiltIns(unittest.TestCase):

    # override
    def assertEqual(self, lhs, rhs):
        if lhs in (NkBool, NkInt, NkString, NkScope, NkSet, NkList):
            super().assertTrue(lhs.eq(rhs) == NK_TRUE)

    def setUp(self): pass

    def load_source(self, source):
        source = source
        tokenizer = Tokenizer(source)
        parser = Parser(tokenizer)

        ir_builder = IRBuilder()

        ast = parser.file()

        ir = ir_builder.build(ast)

        vm = VirtualMachine()

        builtins_scope = NkScope(
            parent=None,
            body_definition=ir,
            parameter_definition=None,
            name='__builtins__'
        )

        inject_builtins(builtins_scope)

        vm.execute(builtins_scope, ir)

        file_scope = vm.stack.pop()
        file_scope.set_as_file_scope()
        file_scope.name = "test_filescope"
        file_scope.members['__name__'] = file_scope.name

        return file_scope

    def load_fixture(self, filepath):
        with open(filepath) as f:
            source = f.read()
            return self.load_source(source)

##########################################################################


    def test_load_source(self):
        scope = self.load_source("a: 5")

        self.assertEqual(scope.resolve("a"), NkInt(5))
    
    def test_nkimport(self):
        scope = self.load_fixture('tests/fixtures/pass/test_import.nk')

        module = scope.resolve_local("module")
        hello = module.resolve_local("hello")
        self.assertEqual(hello, NkString("hello from import_a.nk!!"))

    def test_nkopen(self):
        scope = self.load_source("""
            a: open('tests/fixtures/pass/import_b.nk')
            b: read(a)
            close(a)
        """)

        a = scope.resolve("a")
        b = scope.resolve("b")
        
        self.assertEqual(type(a), NkStream)
        self.assertEqual(b, NkString('b: "hello!"\n'))

    def test_overload_access(self):
        scope = self.load_source("""
            a: {
                e: 5
                __access__: (name) { 
                    return "hi!"
                }
            }

            c: a.f
            d: a.e
        """)

        a = scope.resolve_local("a")
        c = scope.resolve_local("c")
        d = a.resolve_local("e")

        self.assertEqual(c, NkString("hi!"))
        self.assertEqual(d, NkInt(5))

    def test_nkepochms(self):
        ts = time.time_ns()
        scope = self.load_source("""
            a: epochms()
        """)

        a = scope.resolve_local("a")

        self.assertTrue(a.greater(NkInt(ts)))
