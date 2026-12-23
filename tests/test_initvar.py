'''
Created on 2024-01-20

@author: gianni
'''

import unittest
from typing import Any, Optional

from frozendict import frozendict
from datatrees import datatree, Node
from dataclasses import InitVar, field, dataclass


ARGT = str

class TestInitVar(unittest.TestCase):

    
    def test_deep_inheritance_chain(self):
        """Test InitVars through a deep inheritance chain"""

        @datatree(chain_post_init=True)
        class Base:
            base_init: InitVar[ARGT] = None
            base_value: str = ''

            def __post_init__(self, base_init):
                if base_init:
                    self.base_value = f"Base: {base_init}"

        @datatree(chain_post_init=True)
        class Middle(Base):
            middle_init: InitVar[ARGT] = None
            middle_value: str = ''

            def __post_init__(self, base_init, middle_init):
                if middle_init:
                    self.middle_value = f"Middle: {middle_init}"

        @datatree(chain_post_init=True)
        class Derived(Middle):
            derived_init: InitVar[ARGT] = None
            derived_value: str = ''

            def __post_init__(self, base_init, middle_init, derived_init):
            
                if derived_init:
                    self.derived_value = f"Derived: {derived_init}"

        d = Derived(base_init="base", middle_init="middle", derived_init="derived")

        self.assertEqual(d.base_value, "Base: base")
        self.assertEqual(d.middle_value, "Middle: middle")
        self.assertEqual(d.derived_value, "Derived: derived")
    
    def xtest_deep_inheritance_chain_2(self):
        """Test InitVars through a deep inheritance chain"""

        @dataclass#(chain_post_init=True)
        class Base:
            base_init: InitVar[ARGT] = None
            base_value: str = ''

            def __post_init__(self, base_init: str | None):
                if base_init:
                    self.base_value = f"Base: {base_init}"

        @dataclass#(chain_post_init=True)
        class Middle(Base):
            middle_init: InitVar[ARGT] = None
            middle_value: str = ''

            def __post_init__(self, middle_init: str | None, **kwargs: Any):
                if middle_init:
                    self.middle_value = f"Middle: {middle_init}"

        @dataclass#(chain_post_init=True)
        class Derived(Middle):
            derived_init: InitVar[ARGT] = None
            derived_value: str = ''

            def __post_init__(self, derived_init: str | None, **kwargs: Any):
                if derived_init:
                    self.derived_value = f"Derived: {derived_init}"

        d = Derived(base_init="base", middle_init="middle", derived_init="derived")

        self.assertEqual(d.base_value, "Base: base")
        self.assertEqual(d.middle_value, "Middle: middle")
        self.assertEqual(d.derived_value, "Derived: derived")




if __name__ == "__main__":
    unittest.main()
