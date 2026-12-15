#what endpoints should exist

import asyncio
import logging
from datetime import datetime

from fastapi import FastAPI, HTTPException #web framework for https, routing, request parsing http exceptions

from alerts import escalation_loop, fire_initial_alerts
from models import CreateMonitorRequest, MonitorStatus
from store import Monitor, monitors

logging.basicConfig(
    level=logging.INFO,
    #show info
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("watchdog")

app = FastAPI(
    title="Pulse Check API Watchdog Sentinel",
    description="Dead Man's Switch API for CritMon Servers Inc.",
    version="1.0.0", 
)#creates an app instance

async def run_countdown(monitor_id: str):
    #this runs in the back grounnd so it doesn't block the response
    try:
        monitor = monitors.get(monitor_id)
        if not monitor:
            return #monitor doesn't exist nothing to do

        await asyncio.sleep(monitor.timeout) #wait time out seconds

        #refetch after sleeping
        monitor = monitors.get(monitor_id)
        if not monitor or monitor.status == MonitorStatus.paused:
            return

        #if timeout expired, no heartbeat, not paused
        monitor.status = MonitorStatus.down
        monitor.log_event("alert_fired")
        logger.critical(f"Monitor '{monitor_id}' timed out. Firing alert.")
        fire_initial_alerts(monitor_id, monitor.alert_email)

        monitor.escalation_task = asyncio.create_task(
            escalation_loop(monitor_id, monitor.alert_email)
        )

    except Exception as e:
        logger.error(f"run_countdown crashed: {e}") #if any thing crashe log it and move on.


@app.get("/")
def health_status():
    return {
        "Status" : "Ok"
    }

@app.post("/monitors", status_code=201)
async def register_monitor(body: CreateMonitorRequest):

    if body.id in monitors:
        raise HTTPException(
            status_code=409,
            detail=f"Monitor '{body.id}' already exists."
        )

    monitor = Monitor(id=body.id, timeout=body.timeout, alert_email=body.alert_email) # create a new monitor instance from blueprint
    monitor.log_event("registered")
    monitors[body.id] = monitor # save it to the in-memory dict

    monitor.timer_task = asyncio.create_task(run_countdown(body.id))

    return {
        "message":f"Monitor '{body.id}' registered. Countdown started for {body.timeout}s.",
        "id": body.id,
        "status": monitor.status,
    }


@app.post("/monitors/{id}/heartbeat")
async def heartbeat(id: str):
    
    monitor = monitors.get(id)
    if not monitor:
        raise HTTPException(status_code=404, detail=f"Monitor '{id}' not found.")
    
    was_down = monitor.status == MonitorStatus.down
    monitor.cancel_tasks()
    
    monitor.status = MonitorStatus.active
    monitor.last_heartbeat = datetime.utcnow()
    monitor.log_event("recovered" if was_down else "heartbeat")
    
    monitor.timer_task = asyncio.create_task(run_countdown(id))
    # Start a FRESH countdown

    return {
        "message": f"Heartbeat received. Timer reset for {monitor.timeout}s.",
        "id": id,
        "status": monitor.status,
    }


@app.post("/monitors/{id}/pause")
async def pause_monitor(id: str):
    monitor = monitors.get(id)
    if not monitor:
        raise HTTPException(status_code=404, detail=f"Monitor '{id}' not found.")

    if monitor.status == MonitorStatus.paused:
        return {"message": f"Monitor '{id}' is already paused.", "id": id}
    
    monitor.cancel_tasks()
    monitor.status = MonitorStatus.paused
    monitor.log_event("paused")

    return {
        "message": f"Monitor '{id}' paused. Send a heartbeat to resume.",
        "id": id,
        "status": monitor.status,
    }


@app.get("/monitors/{id}")
async def get_monitor(id: str):

    monitor = monitors.get(id)
    if not monitor:
        raise HTTPException(status_code=404, detail=f"Monitor '{id}' not found.")

    return {
        "id": monitor.id,
        "status": monitor.status,
        "timeout": monitor.timeout,
        "alert_email": monitor.alert_email,
        "created_at": monitor.created_at.isoformat(),
        "last_heartbeat": monitor.last_heartbeat.isoformat() if monitor.last_heartbeat else None,
        "history": monitor.history,
    }


@app.get("/monitors")
async def list_monitors():
    return [
        {
            "id": m.id,
            "status": m.status,
            "timeout": m.timeout,
            "alert_email": m.alert_email,
            "created_at": m.created_at.isoformat(),
            "last_heartbeat": m.last_heartbeat.isoformat() if m.last_heartbeat else None,
        }
        for m in monitors.values()
    ]


@app.delete("/monitors/{id}", status_code=200)
async def delete_monitor(id: str):
    monitor = monitors.get(id)
    if not monitor:
        raise HTTPException(status_code=404, detail=f"Monitor '{id}' not found.")

    monitor.cancel_tasks()
    # ALWAYS cancel tasks before deleting
    #
    del monitors[id]
    # del = delete a key from a dict
    return {"message": f"Monitor '{id}' has been removed.", "id": id}