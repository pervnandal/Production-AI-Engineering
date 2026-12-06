from fastapi import FastAPI, HTTPException
import uvicorn
from pydantic import BaseModel

app = FastAPI(
    title="CRUD demo api",
    version="1.0.0",
)


# products str
class Product(BaseModel):
    name: str
    price: float


# Dummy DataBase
products = {
    1: {"name": "Laptop", "price": 50000},
    2: {"name": "Mouse", "price": 1000},
}


@app.get("/")
def home():
    return {"message": "Welcome to CRUD API!"}


# get all products
@app.get("/products")
def get_products():
    return products  # returns all products


# get one products
@app.get("/products/{product_id}")
def get_product(product_id: int):
    if product_id not in products:
        raise HTTPException(status_code=404, detail="product not found")
    return products[product_id]


# Create - Post method
@app.post("/products/{product_id}")
def create_product(product_id: int, product: Product):

    # Check wether product id exists
    if product_id in products:
        raise HTTPException(
            status_code=400,
            detail="Product already exists",
        )

    # adding product to our database
    products[product_id] = product.model_dump()

    return {"message": "Product added successfully", 
            "product": products[product_id]}


# Update - Put method
@app.put("/products/{product_id}")
def update_product(product_id: int, product: Product):
    if product_id not in products:
        raise HTTPException(status_code=404, detail="Product not found")

    # Replacing old product info
    products[product_id] = product.model_dump()
    
    return {"message": "Product updated successfully", 
                "product": products[product_id]}


# Delete method
@app.delete("/products/{product_id}")
def update_product(product_id: int):
    if product_id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
    
    del_product=products.pop(product_id)
    
    return {"message": "Product deleted successfully", 
                    "product": del_product}


# Main
if __name__ == "__main__":
    uvicorn.run("crud_demo:app", host="127.0.0.1", port=8000, reload=True)
