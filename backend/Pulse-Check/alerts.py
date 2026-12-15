# what happens if the device goes down

import asyncio #needed for async sleep in the escalation_loop
import json #convert python dict into json strings for printing
import logging #pythons logging system
from datetime import datetime

logger = logging.getLogger("watchdog.alerts")

ESCALATION_INTERVAL_SECONDS = 300 #5minutes

def fire_initial_alerts(monitor_id: str, alert_email: str):

    alert = {

        "ALERT": f"Device {monitor_id} is down!",
        "alert_email": alert_email,
        "time": datetime.utcnow().isoformat()
    }
    print(json.dumps(alert), flush=True) #flush=true force print immediately without buffering(buffering delays output)
    logger.critical(json.dumps(alert))


async def escalation_loop(monitor_id: str, alert_email: str):
    # this works in the bacground instead of freezing the whole app

    from store import monitors #imported inside the function to avoid circular import bug i encountered early
    count = 1

    while True:

        #pause this coroutine 5 minutes and give control the event loop
        # so other requests can be handled while waiting
        await asyncio.sleep(ESCALATION_INTERVAL_SECONDS)

        monitor = monitors.get(monitor_id) # re-fetch a monitor after sleeping

        if not monitor or monitor.status != "down": #either deleted or the device sent a heartbeat
            break #exits the while true loop

        alert = {
            "ALERT": f"[Escalation # {count}] Device {monitor_id} is STILL down!",
            "alert_email": alert_email,
            "time": datetime.utcnow().isoformat()
        }
        print(json.dumps(alert), flush=True)
        logger.critical(json.dumps(alert))
        monitor.log_event(f"escalation_alert_#{count}")
        count += 1