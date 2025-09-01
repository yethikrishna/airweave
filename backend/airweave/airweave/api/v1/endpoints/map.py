from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

router = APIRouter()


class MapStyle(BaseModel):
    color: str = "#3388ff"
    fillColor: Optional[str] = None
    weight: int = 2
    opacity: float = 0.8
    fillOpacity: Optional[float] = None


class MapLayer(BaseModel):
    id: str
    name: str
    geometry_type: str
    visible: bool = True
    cluster: bool = False
    style: MapStyle = MapStyle()
    description: Optional[str] = None


LAYERS: List[MapLayer] = [
    MapLayer(id="alerts", name="Alerts", geometry_type="Mixed", cluster=True, style=MapStyle(color="#e11d48")),
    MapLayer(id="incidents", name="Incidents", geometry_type="Polygon", cluster=False, style=MapStyle(color="#f59e0b")),
    MapLayer(id="sensors", name="Sensors", geometry_type="Point", cluster=True, style=MapStyle(color="#2563eb")),
    MapLayer(id="forecast", name="Forecast Surfaces", geometry_type="Polygon", visible=False, style=MapStyle(color="#10b981")),
    MapLayer(id="debris", name="Debris Tickets", geometry_type="Point", visible=False, cluster=True, style=MapStyle(color="#9333ea")),
]

STORE: Dict[str, List[Dict[str, Any]]] = {l.id: [] for l in LAYERS}


class IngestBody(BaseModel):
    layerId: str
    features: List[Dict[str, Any]] | Dict[str, Any]
    replace: Optional[bool] = False


@router.get("/layers")
async def get_layers() -> List[MapLayer]:
    return LAYERS


@router.get("/features")
async def get_features(layerId: Optional[str] = Query(None)):
    if layerId:
        if layerId not in STORE:
            raise HTTPException(status_code=404, detail="Layer not found")
        return {"layerId": layerId, "features": STORE[layerId]}
    return {"features": STORE}


@router.post("/ingest")
async def ingest_features(body: IngestBody):
    feats: List[Dict[str, Any]]
    if isinstance(body.features, dict) and body.features.get("type") == "FeatureCollection":
        feats = body.features.get("features", [])
    elif isinstance(body.features, list):
        feats = body.features
    else:
        raise HTTPException(status_code=400, detail="Invalid features format")
    if body.layerId not in STORE:
        raise HTTPException(status_code=404, detail="Layer not found")
    if body.replace:
        STORE[body.layerId] = feats
    else:
        STORE[body.layerId].extend(feats)
    return {"ok": True, "count": len(feats)}
