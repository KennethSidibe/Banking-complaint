from fastapi import FastAPI
from api.complaintRoutes import router as complaintRouter
from api.healthRoutes import router as healthRouter

app = FastAPI()
app.include_router(complaintRouter)
app.include_router(healthRouter)

@app.get('/')
def mainRoute():
    return "Hello World!"
