from fastapi import FastAPI
from engine.risk_engine import RiskEngine

app = FastAPI()

risk_engine = RiskEngine()


@app.get("/")
def home():
    return {"message": "AI Proctoring Monitoring API"}


@app.get("/risk-score")
def get_risk_score():
    return {
        "risk_score": risk_engine.get_score(),
        "status": risk_engine.get_level()
    }


@app.get("/violations")
def get_violations():

    violations = []

    try:
        with open("logs/violations.log", "r") as file:
            violations = file.readlines()
    except:
        pass

    return {"violations": violations}