#what shape does data take in this system
#every thing that enters or leaves the API must match these shape

from pydantic import BaseModel, Field #if the request doesn't match it, automatically gets rejected
from enum import Enum #fixed list of allowed values


#states the monitor will be in
class MonitorStatus(str, Enum):
    """
    the 3 states a monitor can be in

    - active: timer is running, device is healthy
    - down: timer expired with no heartbeart, alert has fired
    - paused: timer is intentionaly stopped, no alerts will fire
    """

    active = "active"
    down = "down"
    paused = "paused"


class CreateMonitorRequest(BaseModel):

    #what the user must send after creating a monitor
    id: str  #unique name of the device
    timeout: int = Field(gt=0) #negative values won't trigger alerts
    alert_email: str

