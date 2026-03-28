from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
import pandas as pd
import numpy as np

app = FastAPI(title="ESMS IoT Data Ingestion API")

# --- Schemas ---
class AirQualityReading(BaseModel):
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    pm2_5: float = Field(..., description="PM 2.5 concentration")
    pm10: float = Field(..., description="PM 10 concentration")
    vocs: Optional[float] = Field(None, description="VOCs level from Minirare 3000+")
    noise_db: Optional[float] = Field(None, description="Acoustic Noise (dB)")

class SensorPayload(BaseModel):
    equipment_id: str
    location_id: str
    readings: List[AirQualityReading]

# --- Mock Data Clean Script ---
def auto_clean_sensor_data(df: pd.DataFrame) -> pd.DataFrame:
    """Tự động làm sạch dữ liệu: loại bỏ giá trị nhiễu hoặc sai số thiết bị"""
    # Xử lý missing values
    df.fillna(method='ffill', inplace=True)
    # Loại bỏ outliers (ví dụ: bụi mịn PM2.5 không thể < 0 hoặc > 2000)
    df['pm2_5'] = np.where((df['pm2_5'] < 0) | (df['pm2_5'] > 2000), np.nan, df['pm2_5'])
    df.dropna(inplace=True)
    return df

# --- API Endpoints ---
@app.post("/api/v1/sensor/ingest", status_code=status.HTTP_202_ACCEPTED)
async def ingest_air_quality_data(payload: SensorPayload):
    # Trích xuất dữ liệu thành DataFrame để apply module làm sạch
    raw_data = [reading.dict() for reading in payload.readings]
    df = pd.DataFrame(raw_data)
    
    if df.empty:
        raise HTTPException(status_code=400, detail="No readings provided")
        
    # Làm sạch dữ liệu tự động
    cleaned_df = auto_clean_sensor_data(df)
    
    # Tại đây: Lưu cleaned_df vào Time-Series Database (ví dụ: TimescaleDB)
    # db.insert_batch(payload.equipment_id, payload.location_id, cleaned_df.to_dict('records'))
    
    return {
        "status": "success",
        "equipment_id": payload.equipment_id,
        "processed_records": len(cleaned_df),
        "message": "Data ingested and cleaned successfully"
    }
