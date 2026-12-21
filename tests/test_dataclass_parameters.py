"""Behavioral parity with the running Python's dataclass decorator."""
import dataclasses as dc
import inspect
import weakref

import pytest

from datatrees import Node, datatree, dtfield
from datatrees.datatrees import scoped_datatree
import datatrees.datatrees as implementation


@pytest.mark.parametrize("name", inspect.signature(dc.dataclass).parameters.keys() - {"cls"})
def test_standard_parameters_are_accepted(name):
    default = inspect.signature(dc.dataclass).parameters[name].default

    class Model:
        value: int = 3

    cls = datatree(**{("repr_" if name == "repr" else name): default})(Model)
    assert cls().value == 3


@pytest.mark.parametrize("decorate", [datatree, scoped_datatree])
def test_repr_uses_deliberate_datatrees_spelling(decorate):
    class Model:
        value: int = 3

    cls = decorate(Model, repr_=False)
    assert cls.__repr__ is object.__repr__
    with pytest.raises(TypeError, match="repr"):
        decorate(repr=False)


def test_legacy_repr_spelling_remains_supported():
    @datatree(repr_=False)
    class Model:
        value: int = 3

    assert Model.__repr__ is object.__repr__


def test_keyword_only_and_match_args():
    @datatree(kw_only=True)
    class Model:
        value: int = 3

    assert Model(value=5).value == 5
    with pytest.raises(TypeError):
        Model(5)
    assert Model.__match_args__ == ()

    @datatree(match_args=False)
    class Unmatched:
        value: int = 3

    assert not hasattr(Unmatched, "__match_args__")


@pytest.mark.parametrize("frozen", [False, True])
def test_slots_with_binding_self_default_and_replace(frozen):
    @datatree
    class Leaf:
        value: int = 3

    @datatree(slots=True, frozen=frozen)
    class Model:
        leaf: Node[Leaf] = Node(Leaf)
        doubled: int = dtfield(self_default=lambda self: self.value * 2)

    first = Model(value=5)
    second = Model(value=7)
    assert not hasattr(first, "__dict__")
    assert first.leaf().value == 5
    assert second.leaf().value == 7
    assert first.doubled == 10
    replaced = dc.replace(first, value=9)
    assert replaced.leaf().value == 9
    assert replaced.doubled == 18
    assert first.leaf().value == 5
    if frozen:
        with pytest.raises(dc.FrozenInstanceError):
            first.value = 12


def test_slots_inherited_post_init_runs_binding_once():
    calls = []

    @datatree(slots=True)
    class Base:
        value: int = 3
        doubled: int = dtfield(self_default=lambda self: calls.append(self.value) or self.value * 2)

    @datatree(slots=True, chain_post_init=True)
    class Derived(Base):
        extra: int = 5

    obj = Derived(value=7)
    assert obj.doubled == 14
    assert calls == [7]
    assert not hasattr(obj, "__dict__")


def test_weakref_slot_matches_python_support():
    class Model:
        value: int = 3

    if "weakref_slot" not in inspect.signature(dc.dataclass).parameters:
        with pytest.raises(TypeError, match="weakref_slot"):
            datatree(slots=True, weakref_slot=True)(Model)
        return
    cls = datatree(slots=True, weakref_slot=True)(Model)
    obj = cls()
    assert weakref.ref(obj)() is obj


def test_weakref_requires_slots():
    class Model:
        value: int = 3

    with pytest.raises(TypeError):
        datatree(weakref_slot=True)(Model)


def test_supported_defaults_reach_dataclass(monkeypatch):
    received = {}
    real_dataclass = implementation.dataclass

    def capture(cls, **options):
        received.update(options)
        return real_dataclass(cls, **options)

    monkeypatch.setattr(implementation, "dataclass", capture)

    @datatree
    class Model:
        value: int = 3

    assert Model().value == 3
    expected = {
        key: parameter.default for key, parameter in inspect.signature(dc.dataclass).parameters.items()
        if key != "cls"
    }
    assert received == expected


def test_field_options_survive_node_injection():
    @datatree
    class Leaf:
        value: int = dtfield(default=3, kw_only=True, repr=False, compare=False, hash=False)

    @datatree
    class Model:
        leaf: Node[Leaf] = Node(Leaf)

    model = Model(value=8)
    assert model.leaf().value == 8
    with pytest.raises(TypeError):
        Model(8)
    injected = next(f for f in dc.fields(Model) if f.name == "value")
    original = dc.fields(Leaf)[0]
    for name in ("kw_only", "repr", "compare", "hash"):
        assert getattr(injected, name) == getattr(original, name)


@pytest.mark.parametrize("options", [dict(order=True), dict(eq=False), dict(unsafe_hash=True), dict(frozen=True)])
def test_generated_methods_match_dataclass(options):
    class Definition:
        value: int = 3

    class PlainDefinition:
        value: int = 3

    tree = datatree(**options)(Definition)
    plain = dc.dataclass(**options)(PlainDefinition)
    assert (tree(3) == tree(3)) == (plain(3) == plain(3))
    if options.get("order"):
        assert tree(2) < tree(3)
    if options.get("unsafe_hash") or options.get("frozen"):
        assert hash(tree(3)) == hash(plain(3))


def test_init_false_preserves_custom_initializer():
    @datatree(init=False)
    class Model:
        value: int

        def __init__(self, value):
            self.value = value + 1

    assert Model(4).value == 5


def test_string_initvar_annotations_are_forwarded_to_post_init():
    @datatree
    class Model:
        __annotations__ = {"initial": "dc.InitVar[int]", "value": int}
        value: int = 0

        def __post_init__(self, initial):
            self.value = initial * 2

    assert Model(initial=5).value == 10


@pytest.mark.skipif("decorator" not in inspect.signature(dc.make_dataclass).parameters,
                    reason="make_dataclass(decorator=) requires Python 3.14+")
def test_make_dataclass_decorator_with_repr_name_adapter():
    def decorate(cls, **options):
        options["repr_"] = options.pop("repr")
        return datatree(cls, **options)

    model = dc.make_dataclass("Model", [("value", int, 3)],
                              decorator=decorate, repr=False, slots=True, kw_only=True)
    obj = model(value=5)
    assert obj.value == 5
    assert model.__repr__ is object.__repr__
    assert not hasattr(obj, "__dict__")
