#how the system store and manage monitor data

import asyncio #for async programming
from datetime import datetime
from typing import Dict, Optional #dict and optional are for type hints (to know what to expect)
from models import MonitorStatus

class Monitor:
    #a blue print for a single device monitor
    
    def __init__(self, id: str, timeout: int, alert_email: str):
        self.id = id #device name
        self.timeout = timeout #count down
        self.alert_email = alert_email #who to notify

        self.status: MonitorStatus = MonitorStatus.active #new monitor starts active
        self.created_at: datetime = datetime.utcnow() #universal timezone, since the actual location won't be known
        self.last_heartbeat: Optional[datetime] = None #no heartbeat arrived yet
        self.timer_task: Optional[asyncio.Task] = None #holds background countdown later
        self.escalation_task: Optional[asyncio.Task] = None
        self.history: list = [] #storing every event looged for audit trail (states of devices)


    def log_event(self, event: str):
        self.history.append({
            "event": event,
            "timestamp": datetime.utcnow().isoformat() #isoformat converts datetime object to a string
        })

    def cancel_tasks(self):
        if self.timer_task and not self.timer_task.done():
            self.timer_task.cancel()

        if self.escalation_task and not self.escalation_task.done():
            self.escalation_task.cancel()
            self.escalation_task = None



monitors: Dict[str, Monitor] = {} # in memory database