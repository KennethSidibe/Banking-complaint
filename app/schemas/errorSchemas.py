from pydantic import BaseModel, Field

# the shape of every error the api sends back
class ErrorResponse(BaseModel):
    code: str
    message: str
    # the brief spells it correlation_id in the json
    correlationId: str = Field(serialization_alias="correlation_id")
