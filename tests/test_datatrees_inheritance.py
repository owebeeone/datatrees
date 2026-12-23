"""
Created on 8 Dec 2021

@author: gianni
"""

from typing import Any
import unittest
from datatrees import datatree, Node, dtfield, field_docs, get_injected_fields
from dataclasses import dataclass, field, Field, MISSING


@datatree(provide_override_field=True)
class LeafType2:
    leaf_a: float = 10
    leaf_b: float = 20

class Test(unittest.TestCase):
    def test_multiple_inheritance_mix_dataclass_datatree_no_pi(self):
        @datatree(chain_post_init=True)
        class A1:
            a1: float = 1
            leaf: Node[LeafType2] = dtfield(default=Node(LeafType2), init=True)
            sx: list[Any] = dtfield(default_factory=lambda: list())

            def __post_init__(self):
                self.sx.append("A1")
                
        leaf = A1().leaf()
        assert leaf.leaf_a == 10
        
        leaf = A1().leaf(leaf_a=20)
        assert leaf.leaf_a == 20

        @datatree(chain_post_init=True)
        class A2:
            a2: float = 1
            sx: list[Any] = dtfield(default_factory=lambda: list())

            def __post_init__(self):
                self.sx.append("A2")


        @datatree(chain_post_init=True)
        class B(A1, A2):
            bx: float = 1
            sx: list[Any] = field(default_factory=lambda: list())
            

        @datatree(chain_post_init=True)
        class C(B):
            bx: float = 1

            def __post_init__(self):
                self.sx.append("C")
        


if __name__ == "__main__":
    unittest.main()
