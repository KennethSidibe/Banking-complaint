from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy.exc import IntegrityError, OperationalError
from api.complaintRoutes import router as complaintRouter
from api.healthRoutes import router as healthRouter
from api.customerRoutes import router as customerRouter
from api.employeeRoutes import router as employeeRouter
from api.complaintStatusRoutes import router as complaintStatusRouter
from api.ragRoutes import router as ragRouter
from api.agentRoutes import router as agentRouter
from api.mcpRoutes import router as mcpRouter
from errors import AppError
from errorHandlers import handleAppError, handleHttpError, handleValidationError, handleIntegrityError, handleDependencyUnavailable
from correlationMiddleware import correlationIdMiddleware
from loggingConfig import setupLogging

setupLogging()

app = FastAPI()
app.include_router(complaintRouter)
app.include_router(healthRouter)
app.include_router(customerRouter)
app.include_router(employeeRouter)
app.include_router(complaintStatusRouter)
app.include_router(ragRouter)
app.include_router(agentRouter)
app.include_router(mcpRouter)

# when this error escapes a route -> call this function (errorHandlers.py)
app.add_exception_handler(AppError, handleAppError)
app.add_exception_handler(StarletteHTTPException, handleHttpError)
app.add_exception_handler(RequestValidationError, handleValidationError)
app.add_exception_handler(IntegrityError, handleIntegrityError)
app.add_exception_handler(OperationalError, handleDependencyUnavailable)

app.middleware("http")(correlationIdMiddleware)

@app.get('/')
def mainRoute():
    return "Hello World!"
