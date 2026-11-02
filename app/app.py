from fastapi import FastAPI
from api.complaintRoutes import router as complaintRouter
from api.healthRoutes import router as healthRouter
from api.customerRoutes import router as customerRouter
from api.employeeRoutes import router as employeeRouter
from api.complaintStatusRoutes import router as complaintStatusRouter

app = FastAPI()
app.include_router(complaintRouter)
app.include_router(healthRouter)
app.include_router(customerRouter)
app.include_router(employeeRouter)
app.include_router(complaintStatusRouter)

@app.get('/')
def mainRoute():
    return "Hello World!"
