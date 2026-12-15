#what endpoints should exist

import asyncio
import logging
from datetime import datetime

from fastapi import FastAPI #web framework for https, routing, request parsing http exceptions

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