import os
from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse
import requests
from datetime import datetime
from zoneinfo import ZoneInfo

app = FastAPI()

API_KEY = os.getenv('API_KEY')
OPERATOR_ID = 'SC'

def get_arrivals_data(stop_code: int, num_arrivals: int = 1):
    """Fetch and parse arrival data from 511 API"""
    url = f'http://api.511.org/transit/StopMonitoring?api_key={API_KEY}&agency={OPERATOR_ID}&stopCode={stop_code}'
    
    try:
        response = requests.get(url)
        response.encoding = 'utf-8-sig'
        data = response.json()
        
        if 'ServiceDelivery' not in data:
            return {"error": "Unexpected response structure"}
        
        stop_visits = data['ServiceDelivery']['StopMonitoringDelivery'].get('MonitoredStopVisit', [])
        
        if not stop_visits:
            return {"error": "No monitored stop visits found"}
        
        # Limit to numArrivals if specified
        if num_arrivals:
            stop_visits = stop_visits[:num_arrivals]
        
        arrivals = []
        for visit in stop_visits:
            monitored_call = visit['MonitoredVehicleJourney']['MonitoredCall']
            
            expected_arrival = monitored_call.get('ExpectedArrivalTime')
            aimed_arrival = monitored_call.get('AimedArrivalTime')
            
            # Parse and convert ExpectedArrivalTime to PST
            if expected_arrival:
                expected_utc = datetime.fromisoformat(expected_arrival.replace('Z', '+00:00'))
                expected_pst = expected_utc.astimezone(ZoneInfo('America/Los_Angeles'))
                expected_time = expected_pst.strftime('%I:%M:%S %p')
            else:
                expected_time = None
            
            # Parse and convert AimedArrivalTime to PST
            if aimed_arrival:
                aimed_utc = datetime.fromisoformat(aimed_arrival.replace('Z', '+00:00'))
                aimed_pst = aimed_utc.astimezone(ZoneInfo('America/Los_Angeles'))
                aimed_time = aimed_pst.strftime('%I:%M:%S %p')
            else:
                aimed_time = None
            
            arrivals.append({
                "expected_arrival": expected_time,
                "aimed_arrival": aimed_time
            })
        
        return {"arrivals": arrivals}
        
    except Exception as e:
        return {"error": str(e)}

@app.get("/arrivals")
async def get_arrivals(
    stopCode: int = Query(..., description="Stop code to query"),
    numArrivals: int = Query(1, description="Number of arrivals to return")
):
    """Get bus/train arrivals for a stop"""
    result = get_arrivals_data(stopCode, numArrivals)
    return JSONResponse(content=result)
