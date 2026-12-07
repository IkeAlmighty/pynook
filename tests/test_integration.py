import unittest
from ir.builder import IRBuilder, COLLECT_DEST, RETURN_DEST, LEAVE_DEST
from vm.interpreter import VirtualMachine, ThrowCompletion
from tokenizer import Tokenizer
from parser import Parser
from runtime.values import *
from exceptions import NkRuntimeException, CompilerException

class TestIntegration(unittest.TestCase):

    # override
    def assertEqual(self, lhs, rhs):
        if type(lhs) in (NkBool, NkInt, NkFloat, NkString, NkScope, NkSet, NkList):
            super().assertTrue(lhs.eq(rhs) == NK_TRUE)

        else:
            super().assertEqual(lhs, rhs)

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

        completion = vm.execute(builtins_scope, ir)
        
        if isinstance(completion, ThrowCompletion):
            raise completion.value.to_rtexception()

        file_scope = vm.stack.pop()
        file_scope.set_as_file_scope()
        file_scope.name = "test_filescope"
        file_scope.members['__name__'] = file_scope.name

        return file_scope

    def load_fixture(self, filepath):
        with open(filepath) as f:
            source = f.read()
            return self.load_source(source)


    ##################################################################
    ################### TEST METHODS #################################
    ##################################################################

    def test_load_source(self):
        scope = self.load_source("a: 5")

        self.assertEqual(scope.resolve("a"), NkInt(5))
    
    def test_reserved_names(self):
        scope = self.load_source("a: 5")

        self.assertEqual(scope.resolve("__file__").name, scope.name)
        self.assertEqual(scope.resolve("__main__").name, scope.name)
        self.assertEqual(scope.resolve("__scope__").name, scope.name)
        self.assertEqual(scope.resolve("__parent__"), scope.parent)
        self.assertEqual(scope.resolve("__name__"), scope.name)

    def test_multiple_assignments(self):
        scope = self.load_source("""
            a: 1
            b: 2
            c: 3
        """)

        self.assertEqual(scope.resolve("a"), NkInt(1))
        self.assertEqual(scope.resolve("b"), NkInt(2))
        self.assertEqual(scope.resolve("c"), NkInt(3))



    def test_nested_scope(self):
        scope = self.load_source("""
            a: {
                b: 5
                c: {
                    d: 6
                }
            }
        """)

        a = scope.resolve("a")
        c = a.resolve("c")

        self.assertEqual(a.resolve("b"), NkInt(5))
        self.assertEqual(c.resolve("d"), NkInt(6))

    def test_file_scope_parent(self):
        scope = self.load_source("a: 5")

        self.assertEqual(
            scope.parent.name,
            "__builtins__"
        )

    def test_parent_scope_resolution(self):
        scope = self.load_source("""
            a: 5

            b: {
                c: a
            }
        """)

        b = scope.resolve("b")

        self.assertEqual(
            b.resolve("c"),
            NkInt(5)
        )

    def test_list_creation(self):
        scope = self.load_source("""
            a: [1, 2, 3]
        """)

        self.assertEqual(
            scope.resolve("a"),
            NkList([
                NkInt(1),
                NkInt(2),
                NkInt(3)
            ])
        )

    def test_set_creation(self):
        scope = self.load_source("""
            a: set[1, 2, 3, 3]
        """)

        self.assertEqual(
            scope.resolve("a"),
            NkSet([
                NkInt(1),
                NkInt(2),
                NkInt(3)
            ])
        )

        self.assertNotEqual(
            scope.resolve("a"),
            NkSet([
                NkInt(1),
                NkInt(2),
                NkInt(3),
                NkInt(4)
            ])
        )

    def test_string_assignment(self):
        scope = self.load_source("""
            "a-1": 6
        """)

        self.assertEqual(
            scope.resolve("a-1"),
            NkInt(6)
        )

    def test_if_statement(self):
        # test that inner scope collects resolvable
        # values after execution:
        scope = self.load_source("""
            a: 2
            if a == 2 {
                a: 3
                c: 6
            }
        """)

        self.assertEqual(scope.resolve("a"), NkInt(3))
        with self.assertRaises(Exception):
            scope.resolve("c")


        # test that the if statement does not run on falsey
        # conditions:
        scope = self.load_source("""
            a: 1
            if a == 2 {
                a: 4
            }
        """)

        self.assertEqual(scope.resolve("a"), NkInt(1))


        # test that members that cannot be resolved by parent
        # scope are not collected to parent scope:
        scope = self.load_source("""
            if true {
                helper: 5
            }
        """)

        with self.assertRaises(Exception):
            scope.resolve("helper")

    def test_while_statement(self):
        scope = self.load_source("""
            a: 0
            while a < 10 {
                a: a + 1
            }
        """)

        self.assertEqual(scope.resolve("a"), NkInt(10))

    def test_store_member(self):
        """
        test that members can be assigned new values.
        """
        scope = self.load_source("""
            a: { b: 5 }
            a.b: 7
        """)
        
        a = scope.resolve("a")
        b = a.resolve("b")
        self.assertEqual(b, NkInt(7))
        self.assertEqual(a.name, "a")

    def test_define_function(self):
        """
        tests that a deferred scope is properly defined.
        """

        scope = self.load_source("""
            a: (c) { b: 3 }
        """)

        a = scope.resolve("a")

        # the deferred scope should not run on creation:
        with self.assertRaises(Exception):
            a.resolve("b")

        # the deferred scope should contain a body_definition 
        # with two instructions:
        self.assertTrue(hasattr(a, "body_definition"))
        self.assertEqual(len(a.body_definition.instructions), 2)

        # the deferred scope should contain a parameter_definition
        # with two instruction:
        self.assertTrue(hasattr(a, "parameter_definition"))
        self.assertEqual(len(a.parameter_definition.instructions), 2)

    def test_collect(self):
        scope = self.load_source("""
            a: 3
            b: {
                a: 6
                c: 3
                collect
            }
        """)

        a = scope.resolve("a")
        self.assertEqual(a, NkInt(6))

    def test_switch_case(self):
        scope = self.load_source("""
            a: "hello"

            switch a {
                case "hello" {
                    a: 32
                    collect
                }

                case 32 {
                    a: "goodbye"
                    collect
                }
            }
        """)

        a = scope.resolve("a")
        self.assertEqual(a,  NkString("goodbye"))

    def test_resolve(self):
        with self.assertRaises(Exception):
            scope = self.load_source("""
                c: 5
                a: {
                    b: {}
                }

                d: a.c
            """)

    def test_empty_scope(self):
        scope = self.load_source("""
            a: {}
        """)
        pass

    def test_destructure(self):
        scope = self.load_source("""
            a: { b: 1 }
            { b }: a
        """)

        b = scope.resolve("b")
        self.assertEqual(b, NkInt(1))

    def test_store_member(self):
        scope = self.load_source("""
            a: { b: 3 }
            a.b: 4
        """)

        a = scope.resolve("a")
        b = a.resolve("b")
        self.assertEqual(b, NkInt(4))

    def test_subscript(self):
        scope = self.load_source("""
            a: [0, 2, 3]
            b: a[1]
        """)

        b = scope.resolve("b")
        self.assertEqual(b, NkInt(2))

        scope = self.load_source("""
            a: { b: "test_b", "e": "test_e" } 
            c: a["b"]
            f: a["e"]
        """)

        c = scope.resolve("c")
        f = scope.resolve("f")

        self.assertEqual(c, NkString("test_b"))
        self.assertEqual(f, NkString("test_e"))

    def test_slice(self):
        #TODO: add support for negative number slices
        scope = self.load_source("""
            a: [0, 2, 3, 4]
            b: a[0:2]
            c: a[:3]
            d: a[2:]
        """)

        b = scope.resolve("b")
        c = scope.resolve("c")
        d = scope.resolve("d")

        self.assertEqual(b, NkList([NkInt(0), NkInt(2)]))
        self.assertEqual(c, NkList([NkInt(0), NkInt(2), NkInt(3)]))
        self.assertEqual(d, NkList([NkInt(3), NkInt(4)]))

    def test_negative_numbers(self):
        scope = self.load_source("""
            a: -1
            b: -35.44
        """)

        a = scope.resolve("a")
        b = scope.resolve("b")

        self.assertEqual(a, NkInt(-1))
        self.assertEqual(b, NkFloat(-35.44))

    def test_deferred_function(self):
        scope = self.load_source("""
            a: () {
                b: 1
            }

            c: a()
        """)

        c = scope.resolve("c")
        self.assertEqual(c, NK_NONE)

    def test_throw(self):
        scope = self.load_source("""
            c: none
            f: {
                a: {
                    try {
                        b: {
                            throw 2
                        }
                    }
                    catch exception {
                        c: exception
                    }
                }
            }
        """)

        c = scope.resolve("c")

        self.assertEqual(c, NkInt(2))

    def test_names(self):
        scope = self.load_source("""
            foo: {
                a: __name__
            }

            b: foo.__name__
        """)
        
        b = scope.resolve("b")
        foo = scope.resolve("foo")
        foo_a = foo.resolve("a")

        self.assertEqual(b, NkString("foo"))
        self.assertEqual(foo_a, NkString("foo"))
        

    def test_operators(self):
        scope = self.load_source("""
            a: 5 + 6
            b: a + 1
        """)

        a = scope.resolve("a")
        b = scope.resolve("b")

        self.assertTrue(a.eq(NkInt(11)))
        self.assertTrue(b.eq(NkInt(12)))


    def test_compiler_exception(self):
        with self.assertRaises(CompilerException) as e:
            self.load_source("""
                a = [0, 1, 2]
            """)

    def test_forin(self):
        scope = self.load_source("""
            a: [1, 3, 5]
            b: 0
            for i in a {
                b: b + i
            }
        """)

        b = scope.resolve("b")
        self.assertEqual(b, NkInt(9))

    def test_nkruntime_exception(self):
        with self.assertRaises(NkRuntimeException) as e:
            self.load_source("""
                a: [0, 1, 2]
                b: a[4]
            """)

            self.assertEqual(e.exc_type, "IndexError")

    def test_binary_in(self):
        scope = self.load_source("""
            a: [1, 2, 3]
            b: 1 in a

            c: { d: "hello" }
            e: 'd' in c
            f: 4 in a
        """)

        b = scope.resolve("b")
        self.assertEqual(b, NK_TRUE)

        e = scope.resolve("e")
        self.assertEqual(e, NK_TRUE)

        f = scope.resolve("f")
        self.assertEqual(f, NK_FALSE)
