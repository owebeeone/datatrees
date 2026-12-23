from dataclasses import field
from datatrees import datatree, Node, dtfield, field_docs, get_injected_fields
from anchorscad_lib.linear import GMatrix

@datatree
class Source:
    value: int = dtfield(1, "The source value")

@datatree
class Target:
    source: Node[GMatrix] = Node(Source, node_doc="Source configuration")
    
x: Node[GMatrix] = Node(Source, node_doc="Source configuration")



@datatree
class A:
    value: int
    dvalue: int = 2
    
@datatree
class B(A):
    bvalue: int
    dvalue: int = field(default=2, init=False)
    dbvalue: int = 2
    
b = B(10, 20, 30)
assert b.value == 10
assert b.bvalue == 20
assert b.dvalue == 2
assert b.dbvalue == 30

@datatree
class Target:
    source: Node[GMatrix] = Node(Source, node_doc="Source configuration")
    
x: Node[GMatrix] = Node(Source, node_doc="Source configuration")

    
# Documentation is preserved and combined
print(field_docs(Target(), 'value'))
assert field_docs(Target(), 'value') == "Source configuration: The source value"

injected_fields = get_injected_fields(Target)
print("xx ", injected_fields, " xx")

@datatree
class RetryPolicy:


    max_attempts: int = 3
    delay_ms: int = 1000
    exponential_backoff: bool = True
    
    def get_delay(self, attempt: int) -> int:
        if self.exponential_backoff:
            return self.delay_ms * (2 ** (attempt - 1))
        return self.delay_ms

@datatree
class ConnectionConfig:
    host: str = "localhost"
    port: int = 5432
    database: str = "mydb"
    username: str = "user"
    password: str = "pass"
    timeout_ms: int = 5000
    
    def get_connection_string(self) -> str:
        return f"postgresql://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"

@datatree
class ConnectionPool:
    # Inject all fields from ConnectionConfig and RetryPolicy
    connection: Node[ConnectionConfig] = Node(ConnectionConfig, prefix="db_")  # All fields will be injected and prefixed with db_
    retry: Node[RetryPolicy] # default value is Node(RetryPolicy)
    
    min_connections: int = 5
    max_connections: int = 20
    
    # Self-defaulting field that depends on other fields
    connection_string: str = dtfield(
        self_default=lambda self: self.connection().get_connection_string(),
        init=False  # Won't appear in __init__ (default is False for self_default)
    )
    
    def __post_init__(self):
        print(f"Initializing pool: {self.connection_string}")
        print(f"Pool size: {self.min_connections}-{self.max_connections}")
        print(f"Retry policy: {self.max_attempts} attempts, starting at {self.delay_ms}ms")

# Usage
pool = ConnectionPool(
    db_host="db.example.com",      # Prefixed field from ConnectionConfig
    db_port=5432,                  # Prefixed field from ConnectionConfig
    max_attempts=5,                # Field from RetryPolicy
    delay_ms=200,                  # Field from RetryPolicy
    min_connections=10             # Direct field
)

# Access injected fields
assert pool.db_host == "db.example.com"
assert pool.max_attempts == 5

# Access the Node directly to create a ConnectionConfig instance
config = pool.connection()
assert config.host == "db.example.com"
assert config.port == 5432

# Use the self-defaulting field
assert "db.example.com:5432" in pool.connection_string

# Use methods from injected classes
retry_delay = pool.retry().get_delay(2)  # Gets exponential delay for 2nd attempt
