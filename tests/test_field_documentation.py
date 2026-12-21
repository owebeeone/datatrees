"""Field documentation interoperates with dataclasses on new and old Python."""
import dataclasses as dc
import inspect
from types import MappingProxyType

import pytest

from datatrees import Node, datatree, dtfield, field_docs


NATIVE_DOC = "doc" in inspect.signature(dc.field).parameters


def test_dtfield_documentation_is_native_when_available():
    @datatree
    class Model:
        value: int = dtfield(3, doc="Number of items")

    assert field_docs(Model, "value") == "Number of items"
    if NATIVE_DOC:
        assert dc.fields(Model)[0].doc == "Number of items"


@pytest.mark.parametrize("metadata", [None, {"external": "kept"}, MappingProxyType({"external": "kept"})])
def test_documentation_preserves_caller_metadata(metadata):
    before = None if metadata is None else dict(metadata)
    result = dtfield(doc="Details", metadata=metadata)
    assert (None if metadata is None else dict(metadata)) == before
    if metadata:
        assert result.metadata["external"] == "kept"


def test_documentation_is_preserved_through_nested_injection():
    @datatree
    class Leaf:
        value: int = dtfield(3, doc="Leaf value", metadata={"external": "kept"})

    @datatree
    class Middle:
        leaf: Node[Leaf] = Node(Leaf, node_doc="Leaf")

    @datatree
    class Root:
        middle: Node[Middle] = Node(Middle, node_doc="Middle")

    assert field_docs(Root, "value") == "Middle: Leaf: Leaf value"
    value = next(f for f in dc.fields(Root) if f.name == "value")
    assert value.metadata["external"] == "kept"
    if NATIVE_DOC:
        assert value.doc == field_docs(Root, "value")


@pytest.mark.skipif(not NATIVE_DOC, reason="dataclasses.field(doc=) requires Python 3.14+")
def test_native_dataclass_docs_are_injected_and_readable():
    @dc.dataclass
    class Leaf:
        value: int = dc.field(default=3, doc="Native value")

    @datatree
    class Root:
        leaf: Node[Leaf] = Node(Leaf, node_doc="Leaf")

    assert field_docs(Leaf, "value") == "Native value"
    assert field_docs(Root, "value") == "Leaf: Native value"
    assert next(f for f in dc.fields(Root) if f.name == "value").doc == "Leaf: Native value"


def test_existing_documentation_wins_and_missing_documentation_is_merged():
    @datatree
    class Leaf:
        value: int = dtfield(3, doc="Leaf value")

    @datatree
    class Root:
        value: int = dtfield(9, doc="Root value")
        leaf: Node[Leaf] = Node(Leaf, node_doc="Leaf")

    @datatree
    class Undocumented:
        value: int = dc.field(default=7, metadata={"external": "kept"})
        leaf: Node[Leaf] = Node(Leaf, node_doc="Leaf")

    assert field_docs(Root, "value") == "Root value"
    assert field_docs(Undocumented, "value") == "Leaf: Leaf value"
    assert Undocumented().value == 7
    value = next(f for f in dc.fields(Undocumented) if f.name == "value")
    assert value.metadata["external"] == "kept"
    if NATIVE_DOC:
        assert value.doc == "Leaf: Leaf value"


def test_undocumented_field_remains_undocumented():
    @datatree
    class Model:
        value: int = dtfield(3)

    assert field_docs(Model, "value") is None
    if NATIVE_DOC:
        assert dc.fields(Model)[0].doc is None
