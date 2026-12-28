from fastapi import FastAPI, status, HTTPException
from pydantic import BaseModel, Field, EmailStr, ConfigDict


app = FastAPI()


class Customer(BaseModel):
    model_config = ConfigDict(strict=True, validate_assignment=True)

    id: int
    name: str = Field(max_length=25, min_length=3)
    email: EmailStr | None = None
    age: int | None = Field(ge=18, le=120, default=None)

    def __str__(self):
        return f"Customer(id={self.id!r},name={self.name!r},email={self.email!r},age={self.age!r})"


class CustomerCreate(BaseModel):
    model_config = ConfigDict(strict=True)

    name : str = Field(min_length=3, max_length=25)
    email : EmailStr | None = None
    age : int | None = Field(ge=18,le=120,default=None)

next_customer_id = 4

customers:list[Customer] = [
    Customer(id=1, name="Shyam", email="shyam@xmpl.com", age=55),
    Customer(id=2, name="Kiran", email="kiran@xmpl.com", age=45),
    Customer(id=3, name="Kishore", email="kishore@xmpl.com", age=46),
]

@app.get("/api/customers")
def get_customers():
    return customers

@app.get("/api/customers/{customer_id}")
def get_customer_by_id(customer_id: int):

    result = [c for c in customers if c.id==customer_id]
    if len(result) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No customer found for id {customer_id}"
        )

    return result[0]


@app.post("/api/customers", status_code=status.HTTP_201_CREATED, response_model=Customer)
def post_customers(payload: CustomerCreate):
    global next_customer_id
    c1 = Customer(id=next_customer_id, **payload.model_dump())
    customers.append(c1)
    next_customer_id += 1
    return c1

@app.put("/api/customers/{customer_id}")
def put_customers(customer_id: int):
    return {"message": f"PUT customers (for id {customer_id}) not ready yet"}

@app.delete("/api/customers/{customer_id}")
def delete_customers(customer_id: int):
    return {"message": f"DELETE customers (for id {customer_id})  not ready yet"}

@app.patch("/api/customers/{customer_id}")
def patch_customers(customer_id: int):
    return {"message": f"PATCH customers (for id {customer_id})  not ready yet"}

