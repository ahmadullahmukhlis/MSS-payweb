from dataclasses import dataclass
import httpx

class CircuitOpen(RuntimeError):pass

def failure_statuses(values):
    values=frozenset(values)
    if not values or any(type(v) is not int or not 400<=v<=599 for v in values):raise ValueError("Invalid failure statuses")
    return values

def circuit_failure(response,*,statuses=(429,502,503,504)):
    return response.status_code in failure_statuses(statuses)

def circuit_admit(breaker):
    if breaker.permits() is not True:raise CircuitOpen("Service circuit open")
    return True

def circuit_record(breaker,response,*,statuses=(429,502,503,504)):
    if circuit_failure(response,statuses=statuses):breaker.failure()
    else:breaker.reset()
    return response

class CircuitHttp:
    """Tracks final service outcomes, not individual internal retry attempts."""
    def __init__(self,client,breaker,*,statuses=(429,502,503,504)):
        self.client=client
        self.breaker=breaker
        self.statuses=failure_statuses(statuses)
    def request(self,method,path,**options):
        circuit_admit(self.breaker)
        try:response=self.client.request(method,path,**options)
        except httpx.TransportError:
            self.breaker.failure()
            raise
        return circuit_record(self.breaker,response,statuses=self.statuses)
    def get(self,path,**options):
        return self.request("GET",path,**options)
    def post(self,path,**options):
        return self.request("POST",path,**options)
    def put(self,path,**options):
        return self.request("PUT",path,**options)
    def delete(self,path,**options):
        return self.request("DELETE",path,**options)
    def permits(self):
        return self.breaker.permits() is True
