import unittest
from datatrees import datatree, dtargs, override, Node, dtfield, field_docs, get_injected_fields, _process_datatree
from dataclasses import dataclass, field, Field, MISSING
import builtins
from typing import Any, ClassVar


def dataclass_capture(*argz: Any, **kwargs: Any) -> tuple[tuple[Any], dict[str, Any]]:
    return (argz, kwargs)

class Test(unittest.TestCase):
    def test_multiple_inheritance_mix_dataclass_datatree_no_pi(self):
        @datatree
        class A1:
            a1: float = 1
            sx: list[Any] = field(default_factory=lambda: list())

            def __post_init__(self):
                self.sx.append("A1")
                
        
        @datatree
        class A2:
            a2: float = 1
            sx: list[Any] = field(default_factory=lambda: list())

            def __post_init__(self):
                self.sx.append("A2")

        @datatree
        class B(A1, A2):
            bx: float = field(default=1)
            sx: list[Any] = field(default_factory=lambda: list())
            
            def __post_init__(self):
                self.sx.append("B")

        @datatree
        class C(B):
            bx: float = field(default=1)

            def __post_init__(self):
                self.sx.append("C")


if __name__ == "__main__":
    unittest.main()
