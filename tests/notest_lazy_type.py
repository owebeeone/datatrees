import unittest
from typing import get_type_hints, List, Dict
from datatrees.lazy_type import LazyTypeResolver

class TestLazyType(unittest.TestCase):

    def xtest_direct_resolution(self):
        """Tests that the resolver returns an existing type directly."""
        local_scope = {'MyClass': int}
        resolver = LazyTypeResolver(local_scope, {})
        self.assertIs(resolver['MyClass'], int)

    def xtest_lazy_resolution(self):
        """Tests that the resolver returns a LazyType for a forward reference."""
        local_scope = {}
        global_scope = {}
        resolver = LazyTypeResolver(local_scope, global_scope)

        # 'MyFutureClass' doesn't exist yet
        lazy_type = resolver['MyFutureClass']
        self.assertTrue(hasattr(lazy_type, 'resolve'), "Should be a LazyType placeholder")
        self.assertNotIsInstance(lazy_type, type(type))

    def xtest_lazy_type_resolve_later(self):
        """Tests that a LazyType can be resolved after the type is defined."""
        local_scope = {}
        global_scope = {}
        resolver = LazyTypeResolver(local_scope, global_scope)

        lazy_type = resolver['MyFutureClass']

        # Now, define the class in the scope
        class MyFutureClass:
            pass
        global_scope['MyFutureClass'] = MyFutureClass

        # The original LazyType should now be able to resolve
        resolved_type = lazy_type.resolve()
        self.assertIs(resolved_type, MyFutureClass)

    def test_get_type_hints_with_forward_ref(self):
        """Tests integration with get_type_hints for a simple forward reference."""
        
        class MyClass:
            # 'A' is a forward reference
            attr: 'A'

        class A:
            pass
        
        # Simulate a real scope
        scope = {'MyClass': MyClass, 'A': A}
        
        # Use a resolver that does NOT yet know about 'A'
        resolver = LazyTypeResolver({}, scope)
        
        # This would normally fail, but our resolver catches it
        lazy_hints = get_type_hints(MyClass, localns=None, globalns=scope)
        lazy_hints = get_type_hints(MyClass, localns=None, globalns=resolver)
        lazy_type_for_a = lazy_hints['attr']

        self.assertNotEqual(lazy_type_for_a, A, "Should not be the real type yet")
        
        # Now, resolve it
        self.assertIs(lazy_type_for_a.resolve(), A)
        
    def xtest_get_type_hints_with_generic_forward_ref(self):
        """Tests integration with get_type_hints for a generic forward reference."""

        class AnotherClass:
            pass

        class Container:
            # List['AnotherClass'] is a generic forward reference
            items: List['AnotherClass']
            mapping: Dict[str, 'AnotherClass']

        # Simulate a scope where AnotherClass is not yet defined for the resolver
        resolver = LazyTypeResolver(locals(), {})
        lazy_hints = get_type_hints(Container, globalns=resolver)

        # Test List['AnotherClass']
        list_hint = lazy_hints['items']
        self.assertEqual(list_hint.__origin__, list)
        lazy_type_in_list = list_hint.__args__[0]
        self.assertIs(lazy_type_in_list.resolve(), AnotherClass)

        # Test Dict[str, 'AnotherClass']
        dict_hint = lazy_hints['mapping']
        self.assertEqual(dict_hint.__origin__, dict)
        lazy_type_in_dict_value = dict_hint.__args__[1]
        self.assertIs(lazy_type_in_dict_value.resolve(), AnotherClass)

    def xtest_lazy_type_is_not_instantiable(self):
        """Ensures that the LazyType placeholder itself cannot be instantiated."""
        resolver = LazyTypeResolver({}, {})
        lazy_type = resolver['SomeClass']

        with self.assertRaises(TypeError):
            lazy_type()

if __name__ == '__main__':
    unittest.main()

