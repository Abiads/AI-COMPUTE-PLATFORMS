"""
Pydantic basics

Exploring the fundamentals of pydantic
"""


from pydantic import BaseModel, ConfigDict, Field, EmailStr, field_validator

class Address(BaseModel):
    model_config = ConfigDict(validate_assignment=True)
    street: str | None = None
    city: str | None = None
    state: str | None = None

    @field_validator("city")
    @classmethod
    def city_validator(cls, value):
        allowed_values = ["Mysore", "Bengaluru", "Delhi", "Hyderabad", "Mumbai", "Chennai", "Madras", "Bombay", "Bangalore", "New Delhi"]

        if value not in allowed_values:
            raise ValueError("city must be one of " 
                             + ", ".join(allowed_values))
        
        return value

    def __str__(self):
        return f"Address(street={self.street!r},city={self.city!r},state={self.state!r})"

class Customer(BaseModel):
    model_config = ConfigDict(strict=True, validate_assignment=True)

    id: int
    name: str = Field(max_length=25, min_length=3)
    email: EmailStr | None = None
    age: int | None = Field(ge=0, le=120, default=None)
    address: Address | None = None

    def __str__(self):
        return f"Customer(id={self.id!r},name={self.name!r},email={self.email!r},age={self.age!r},address={self.address!r})"


c1 = Customer(
    id=101,     # "C101", "101"
    name="Vishal",
    email="vishal@xmpl.com",
    age=33
)

print(c1)
print(f"{type(c1.id) = }")

c2 = Customer(
    id=102,
    name="Suresh",
    email="suresh@xmpl.com"
)
print(c2)

c3 = Customer(
    id=103,
    name="Ramesh",
    address={
        "city": "Delhi",
        "state": "Karnataka"
    }  # pydantic automatically converts this into Address object
)
print(c3)

print(f"{type(c3) = }")

d3 = c3.model_dump()    # returns a dict version of c3
j3 = c3.model_dump_json(exclude={"address", "age"}) # return JSON string of c3

print(f"{type(d3) = }")
print(f"{d3 = }")

print(f"{type(j3) = }")
print(f"{j3 = }")

c3.address.city = "Mysore"
print(c3)