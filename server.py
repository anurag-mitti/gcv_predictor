import os
import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.v2_engine import CoalGCVv2Engine

app = FastAPI(title="Coal GCV Predictor v2 API (Indian Gondwana & Global)")

v2_engine = CoalGCVv2Engine(BASE_DIR)
print("[INFO] Coal GCV v2 production engine initialized cleanly.")


class PredictionRequest(BaseModel):
    moisture: float = Field(..., ge=0.0, le=55.0)
    volatile_matter: float = Field(..., ge=0.5, le=65.0)
    ash: float = Field(..., ge=0.2, le=70.0)
    fixed_carbon: Optional[float] = Field(None, ge=0.0, le=95.0)
    basis: str = Field("equilibrated", description="equilibrated, air_dried, as_received, or dry")
    region: str = Field("Unknown", description="Jharia/Dhanbad, Raniganj, Other_India, Global, or Unknown")
    model_type: str = Field("normal", description="Backward-compatible UI mode toggle (normal or bituminous)")


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "model_version": "v2.6_regime_moe",
        "strictly_proximate_only": True,
        "features_count": len(v2_engine.feature_names),
    }


@app.post("/api/predict")
def predict_gcv(req: PredictionRequest):
    region_in = req.region
    if region_in == "Unknown" and req.model_type.lower().strip() == "bituminous":
        # Preserves seamless UX when switching to Bituminous / Coking mode in existing UI
        region_in = "Jharia/Dhanbad"

    try:
        return v2_engine.predict_single(
            moisture=float(req.moisture),
            volatile_matter=float(req.volatile_matter),
            ash=float(req.ash),
            fixed_carbon=float(req.fixed_carbon) if req.fixed_carbon is not None else None,
            basis=req.basis,
            region=region_in,
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


os.makedirs(BASE_DIR / "static", exist_ok=True)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.mount("/models", StaticFiles(directory=str(BASE_DIR / "models")), name="models")


@app.get("/")
def serve_index():
    return FileResponse(str(BASE_DIR / "static" / "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)
