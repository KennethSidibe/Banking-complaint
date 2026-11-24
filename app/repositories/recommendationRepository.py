from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session
from sqlalchemy import select
from models.models import Recommendation

class RecommendationRepository:
    session:Session

    def __init__(self, session:Session):
        self.session = session

    def getRecommendationById(self, recommendationId:str):
        return self.session.get(Recommendation, recommendationId)

    def getLastRecommendationId(self):
        return self.session.scalars(
            select(Recommendation.recommendationId)
            .order_by(Recommendation.recommendationId.desc())
            .limit(1)
            ).first()

    def addRecommendation(self, recommendationId:str, investigationId:str, text:str, confidenceScore:Decimal | None):
        recommendation = Recommendation(
            recommendationId=recommendationId,
            investigationId=investigationId,
            recommendationText=text,
            confidenceScore=confidenceScore,
            generatedAt=datetime.now()
        )
        self.session.add(recommendation)
        return recommendation

    def commitChanges(self):
        self.session.commit()
