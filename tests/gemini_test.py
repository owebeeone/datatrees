#

from datatrees import datatree, Node, dtfield

# Base components (types/classes)
@datatree
class Material:
    color: str = "white"
    roughness: float = 0.5

@datatree
class Transform:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    scale: float = 1.0

# Composite object: Sphere
@datatree
class Sphere:
    radius: float = 1.0
    # Correct: Pass the CLASS (type) to Node, not an instance.
    material: Node[Material] = Node(Material)
    transform: Node[Transform] = Node(Transform)

# Composite object: Scene
@datatree
class Scene:
    # Correct: Pass the CLASS (type) to Node.
    my_sphere: Node[Sphere] = Node(Sphere) 
    
    sky_color: str = "blue"

# Now, let's create instances demonstrating the direct parameter passing
# This part remains the same, as the injection mechanism is consistent.
red_sphere = Sphere(
    radius=2.5,
    color="red",         # Injected from Material
    roughness=0.8,       # Injected from Material
    x=10.0,              # Injected from Transform
    y=5.0,               # Injected from Transform
    scale=2.0            # Injected from Transform
)

print("--- Red Sphere Details (Corrected Node Definition) ---")
print(f"Sphere radius: {red_sphere.radius}")
print(f"Sphere material color: {red_sphere.material().color}")
print(f"Sphere transform X position: {red_sphere.transform().x}")


my_scene = Scene(
    sky_color="dawn_sky",
    radius=3.0,          # Injected from my_sphere
    color="blue",        # Injected from my_sphere.material
    roughness=0.1,       # Injected from my_sphere.material
    x=0.0,               # Injected from my_sphere.transform
    y=0.0,               # Injected from my_sphere.transform
    z=50.0,              # Injected from my_sphere.transform
    scale=1.0            # Injected from my_sphere.transform
)

print("\n--- Scene Details (Corrected Node Definition) ---")
print(f"Scene sky color: {my_scene.sky_color}")
print(f"Scene's sphere material color: {my_scene.my_sphere().material().color}")
print(f"Scene's sphere transform Z position: {my_scene.my_sphere().transform().z}")

# If you want to provide an *existing instance* as the default or override,
# you would pass it via the 'default' argument to Node:
@datatree
class CustomObject:
    name: str
    data: int

@datatree
class Container:
    # Default for 'obj' is an instance of CustomObject with name="default" and data=0
    name: str = "default"
    data: int = 0
    obj: Node[CustomObject]

# Create a container using the default values
container1 = Container()
print(f"\nContainer 1: {container1.obj().name}, {container1.obj().data}")

# Override 'data' directly
container2 = Container(data=99)
print(f"Container 2: {container2.obj().name}, {container2.obj().data}")

# Provide a completely different instance
container3 = Container(name="override", data=1000)
print(f"Container 3: {container3.obj().name}, {container3.obj().data}")

##from datatrees import datatree, Node

print("--------------------------------")

@datatree
class SimpleObject:
    value: int = 0

@datatree
class Container:
    nested: Node[SimpleObject] = Node(SimpleObject)

# Create a container instance
my_container = Container()

# Call the Node field multiple times
obj1 = my_container.nested()
obj2 = my_container.nested()

print(f"obj1: {obj1}")
print(f"obj2: {obj2}")
print(f"Are obj1 and obj2 the same object? {obj1 is obj2}")

# Let's change a value on obj1 and see if obj2 is affected
obj1.value = 100
print(f"obj1.value: {obj1.value}")
print(f"obj2.value: {obj2.value}") # obj2.value should still be 0

# Now, let's create a container and pass a value to the nested object
my_container_with_value = Container(value=50)

obj3 = my_container_with_value.nested()
obj4 = my_container_with_value.nested()

print(f"\nobj3: {obj3}")
print(f"obj4: {obj4}")
print(f"Are obj3 and obj4 the same object? {obj3 is obj4}")
print(f"obj3.value: {obj3.value}")
print(f"obj4.value: {obj4.value}")

@datatree
class Config:
    base_value: int = 10
    # This self_default depends on base_value
    computed: int = dtfield(
        self_default=lambda self: self.base_value * 2,
        init=True  # Living dangerously! This field can now be injected
    )

@datatree
class Base:
    def __post_init__(self):
        print("Base __post_init__")
        self.calls = ["Base"]

@datatree(chain_post_init=True)
class Child(Base):
    child_node: Node[Config] = Node(Config)
    
    def __post_init__(self):
        print("Child __post_init__")
        # self.calls already exists from Base.__post_init__
        self.calls.append("Child")
        
# Initialization order:
# 1. All fields initialized
# 2. Datatrees initialization (Node binding, self_defaults)
# 3. Base.__post_init__() 
# 4. Child.__post_init__()

child = Child()
print(child.calls)  # ["Base", "Child"]

from typing import TypeVar, Generic

T = TypeVar('T')

@datatree
class Container(Generic[T]):
    value: T
    processor: Node[T] = Node(lambda x: x * 2)  # Injects field x

container = Container[int](value=10, x=10)
assert container.value == 10
assert container.processor() == 20  # Note the () call!

print(container)

