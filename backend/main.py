
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import services
import asyncio
from contextlib import asynccontextmanager

# Global State
app_state = {
    "products": []
}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Load and Analyze Data
    print("Initiating Data Analysis...")
    df = services.load_data()
    if not df.empty:
        # Group by product and analyze
        unique_products = df['product_name'].unique()
        tasks = []
        for product in unique_products:
            product_df = df[df['product_name'] == product]
            reviews = product_df['description'].tolist()
            # Get image url (take first one, they should be identical for same product)
            image_url = product_df.iloc[0]['image_url'] if 'image_url' in product_df.columns else "/images/default.jpg"
            
            tasks.append(services.analyze_product_structure_async(product, reviews, image_url))
        
        app_state["products"] = await asyncio.gather(*tasks)
        print("Analysis Complete.")
    else:
        print("No data loaded.")
    
    yield
    
    # Shutdown
    app_state["products"] = []

app = FastAPI(lifespan=lifespan)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class ChatRequest(BaseModel):
    query: str

class ProductRecommendation(BaseModel):
    product_name: str
    reasoning: str
    relevant_criteria: Optional[str] = None

class ChatResponse(BaseModel):
    message: str
    recommended_products: List[ProductRecommendation]
    others_critique: Optional[str] = ""
    suggested_criteria: Optional[List[str]] = []
    error_details: Optional[str] = None
    latency: float

@app.get("/api/products")
async def get_products():
    return app_state["products"]

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not app_state["products"]:
        raise HTTPException(status_code=503, detail="System initializing, please wait.")
        
    response = await services.get_chat_response_async(request.query, app_state["products"])
    return response

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
