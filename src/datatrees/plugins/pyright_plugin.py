from typing import Any, Type
from pyright.node import (
    Plugin,
    Hook,
    ClassContext,
    evaluate_expression,
)
from typing import (
    FunctionType,
    ClassType,
    Type,
    UnknownType,
    OverloadedFunctionType,
)
from pyright.parse_tree import NameNode, ExpressionNode, ClassNode, StatementListNode

class DatatreePlugin(Plugin):
    @Hook
    def on_class_decorate(self, ctx: ClassContext) -> None:
        """
        Hook that is called when a class is decorated.
        This is where we will implement the logic to handle the @datatree decorator.
        """
        for decorator in ctx.class_node.decorators:
            # Resolve the decorator to its actual type.
            decorator_type = ctx.evaluator.evaluate_expression(decorator)
            
            if (
                isinstance(decorator_type, (FunctionType, OverloadedFunctionType))
                and decorator_type.function_details
                and decorator_type.function_details.full_name == "datatrees.datatrees.datatree"
            ):
                self.handle_datatree_decorator(ctx.class_node, ctx.evaluator)
                return

    def handle_datatree_decorator(self, class_node: ClassNode, evaluator: Any) -> None:
        """
        This function will contain the main logic for transforming the class
        definition based on the @datatree rules.
        """
        original_init_type = evaluator.get_dataclass_init_type(class_node)

        if not original_init_type or not isinstance(original_init_type, FunctionType):
            return

        new_params: list[Any] = []
        if original_init_type.function_details:
            for param in original_init_type.function_details.parameters:
                field = self._find_field(class_node, param.name)
                if field and self._is_node_field(field, evaluator):
                    continue

                # TODO: Also filter for self_default=... fields

                new_params.append(param)
            
            # TODO: Add injected fields from Nodes

            # Create a new __init__ signature
            new_init_details = original_init_type.function_details.clone(parameters=new_params)
            new_init_type = FunctionType.create_instance(
                function_details=new_init_details
            )
            
            # This is the magic. We find the __init__ method on the class
            # and tell the evaluator to use our new signature for it.
            init_method_node = self._find_or_create_init(class_node)
            if init_method_node:
                 evaluator.set_function_type_for_node(init_method_node, new_init_type)

    def _find_or_create_init(self, class_node: ClassNode) -> NameNode | None:
        # Simplified: assumes __init__ is not user-defined for now.
        # In a real implementation, we'd need to handle merging with user-defined __init__.
        for statement in class_node.suite.statements:
            if (
                isinstance(statement, NameNode)
                and statement.value == "__init__"
            ):
                return statement
        return None

    def _find_field(self, class_node: ClassNode, name: str) -> ExpressionNode | None:
        # Find the variable declaration in the class body
        for statement in class_node.suite.statements:
            if (
                hasattr(statement, "left")
                and isinstance(statement.left, NameNode)
                and statement.left.value == name
            ):
                return statement
        return None
        
    def _is_node_field(self, field_node: ExpressionNode, evaluator: Any) -> bool:
        # This is where we check the type annotation of the field
        if not hasattr(field_node, "type_annotation"):
            return False
            
        annotation_type = evaluator.evaluate_expression(field_node.type_annotation)
        
        if isinstance(annotation_type, ClassType) and annotation_type.class_details:
             # This check needs to be more robust, handling generics like Node[Leaf]
             # and also subclasses of Node.
            if annotation_type.class_details.full_name == "datatrees.datatrees.Node":
                return True

        # Also handle generic aliases like `Node[Leaf]`
        if hasattr(annotation_type, "type_arguments"):
            base_type = annotation_type.type_arguments[0]
            if isinstance(base_type, ClassType) and base_type.class_details:
                if base_type.class_details.full_name == "datatrees.datatrees.Node":
                    return True

        return False


def plugin() -> Type[Plugin]:
    """
    This function is the entry point for the plugin.
    Pyright will call this function to get the plugin class.
    """
    return DatatreePlugin 