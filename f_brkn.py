def _get_post_init_parameter_map(
    hints_cache: dict[type, dict[str, Any]],
    clz: type, 
    post_init_new_name: str, 
    post_init_orig_name: str
) -> dict[int, list[_PostInitParameter]]:
    """
    Returns a map of all the post-init parameters for a class and its
    base classes.
    """
    fields: dict[str, tuple[Field, _PostInitParameter]] = {}
    dataclass_parents: list[_PostInitClasses] = []

    for i, b in tuple(enumerate(clz.__mro__))[-2:0:-1]:
        orig_post_init_func = b.__dict__.get(post_init_new_name, None)
        override_post_init_func = b.__dict__.get(post_init_orig_name, None)
        base_dataclass_fields = getattr(b, "__dataclass_fields__", None)
        base_fields: dict[str, tuple[Field, _PostInitParameter]] = {}
        if base_dataclass_fields is not None:
            for f in base_dataclass_fields.values():
                v = (f, _PostInitParameter(f.name, f._field_type is not _FIELD_INITVAR))
                if not v[1].is_in_self:
                    base_fields[f.name] = v
                fields[f.name] = v
            if orig_post_init_func is not None:
                # This is a datatree class with a renamed __post_init__ function.
                # When chaining we will pass initvar parameters to this post-init function.
                dataclass_parents.append(
                    _PostInitClasses(i, orig_post_init_func, post_init_new_name, base_fields)
                )

            elif override_post_init_func is not None and not hasattr(
                override_post_init_func, DATATREE_POST_INIT_SENTIENEL_NAME
            ):
                # The base class has a __post_init__ and is a dataclass (not a datatree).
                # When chaining we can pass initvar parameters to this post-init function.
                dataclass_parents.append(
                    _PostInitClasses(i, override_post_init_func, post_init_orig_name, base_fields)
                )
        elif override_post_init_func is not None:
            # The base class has a __post_init__ function but is not a dataclass.
            # When chaining we can call this function without any parameters.
            dataclass_parents.append(
                _PostInitClasses(i, override_post_init_func, post_init_orig_name, {})
            )

    cls_annotations = get_annotations(hints_cache, clz)

    for name, typ in cls_annotations.items():
        # Skip ClassVar fields - they are not instance fields
        if _is_classvar(typ):
            continue
        field_info = clz.__dict__.get(name)
        fields[name] = (field_info, _PostInitParameter(name, not _is_initvar(typ)))

    result: dict[int, tuple[list[_PostInitParameter], str]] = {}
    for post_init_class in dataclass_parents:
        b = clz.__mro__[post_init_class.mro_index]
        post_init_params: list[_PostInitParameter] = (
            [
                fields[f.name][1]
                for f in b.__dataclass_fields__.values()
                if f._field_type is _FIELD_INITVAR
            ]
            if hasattr(b, "__dataclass_fields__")
            else []
        )
        result[post_init_class.mro_index] = (post_init_params, post_init_class.post_init_name)

    result[0] = ([t[1] for t in fields.values() if not t[1].is_in_self], post_init_new_name)

    return result
