'''
This module provides a mechanism for lazily resolving type hints, which is crucial
for handling forward references in `get_type_hints` without causing an immediate `NameError`.

The standard `get_type_hints()` function is eager and will fail if it encounters
a forward reference to a type that has not yet been defined. This module implements
a strategy to work around this limitation by providing a custom dictionary-like object
to `get_type_hints`.

The strategy is as follows:
1. `LazyTypeResolver` is a custom mapping (dict-like) object that wraps the global
   and local scopes where type hints should be resolved.
2. When `get_type_hints` looks up a name in this resolver (a `__getitem__` call),
   if the name is not found in the actual scopes, the resolver does not raise a `KeyError`.
3. Instead, it returns a `LazyType` instance. This acts as a placeholder for the
   unresolved forward reference.
4. `get_type_hints` can then complete successfully, returning a dictionary containing
   a mix of actual resolved types and `LazyType` placeholders.
5. Downstream code can then inspect the results and choose to either resolve the `LazyType`
   at a later time or raise a more specific error if an essential type is unresolved.
'''

from typing import Any, Generic, TypeVar
import itertools

_T = TypeVar("_T")


def make_lazy_type(anno: str, resolver: 'LazyTypeResolver') -> type[Any]:
    class LazyType(Generic[_T]):
        """A placeholder for a type hint that could not be resolved at introspection time.

        This object is returned by `LazyTypeResolver` when `get_type_hints` encounters
        a forward reference. It holds the original string representation of the
        annotation and a reference to the resolver that can be used to attempt
        resolution at a later point.
        """
        ANNO = anno
        RESOLVER = resolver
        
        def __new__(clz, *args: Any, **kwargs: Any) -> Any:
            raise NotImplementedError("LazyType is not instantiable")

        @classmethod
        def resolve(clz) -> Any:
            return clz.RESOLVER.resolve(clz.ANNO)
        
        __name__ = ANNO
        __qualname__ = ANNO

    return LazyType


class LazyTypeResolver(dict):
    """A dict-like object passed as the `globalns` to `get_type_hints`.

    This class overrides the standard dictionary behavior to enable lazy
    type resolution. When `get_type_hints` requests a key (a type name),
    this class first attempts to resolve it within the provided `localns`
    and `globalns`.

    If the name cannot be resolved (i.e., it's a forward reference to a
    not-yet-defined type), instead of raising a `KeyError`, this class
    returns a `LazyType` object. This placeholder allows `get_type_hints`
    to complete without error.
    """
    def __init__(self, localns: dict[str, Any] | None, globalns: dict[str, Any] | None):
        if globalns is None:
            # get the current module's globals - both can't be None.
            globalns = globals()
        self.localns = localns
        self.globalns = globalns
        
    def __getitem__(self, key: str) -> Any:
        result = self.resolve(key)
        if result is None:
            return make_lazy_type(key, self)
        return result
    
    def resolve(self, key: str) -> Any:
        if self.localns and key in self.localns:
            return self.localns[key]
        elif key in self.globalns:
            return self.globalns[key]
        return None

    # Override the rest of the dict methods to make it look like a dict.
    def __contains__(self, key: str) -> bool:
        return True
    
    def __setitem__(self, key: str, value: Any):
        raise NotImplementedError("LazyTypeResolver is read-only")
    
    def __delitem__(self, key: str):
        raise NotImplementedError("LazyTypeResolver is read-only")
    
    def __iter__(self):
        """Yields all keys from localns, then unique keys from globalns."""
        if not self.localns:
            return iter(self.globalns)
        return iter(itertools.chain(
            self.localns.keys(),
            (k for k in self.globalns if k not in self.localns)
        ))
        
    def items(self):
        raise NotImplementedError("LazyTypeResolver is not iterable")
    
    def keys(self):
        raise NotImplementedError("LazyTypeResolver is not iterable")
    
    def values(self):
        raise NotImplementedError("LazyTypeResolver is not iterable")
    
    def __len__(self) -> int:
        return (len(set(self.localns.keys()) if self.localns else 0) \
            | set(self.globalns.keys()) if self.globalns else [])
    
    def __eq__(self, other: Any) -> bool:
        raise NotImplementedError("LazyTypeResolver is not comparable")
    
    def __ne__(self, other: Any) -> bool:
        raise NotImplementedError("LazyTypeResolver is not comparable")
    
    def __hash__(self) -> int:
        return hash(self.localns) + hash(self.globalns)
    
    def __str__(self) -> str:
        return str(self.localns) + str(self.globalns)
    
    def __repr__(self) -> str:
        return f"LazyTypeResolver({self.localns}, {self.globalns})"