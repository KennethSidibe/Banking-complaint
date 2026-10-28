from fastapi import FastAPI
from api.complaintRoutes import router as complaintRouter

app = FastAPI()
app.include_router(complaintRouter)

@app.get('/')
def mainRoute():
    return "Hello World!"
