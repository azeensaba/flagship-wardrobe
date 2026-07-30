from time import perf_counter
from uuid import uuid4
import structlog
from opentelemetry import metrics
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
log=structlog.get_logger();meter=metrics.get_meter("wardrobe.http");latency=meter.create_histogram("http.server.duration",unit="ms");errors=meter.create_counter("http.server.errors")
class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self,request:Request,call_next):
        request_id=request.headers.get("X-Request-ID") or str(uuid4());request.state.request_id=request_id;structlog.contextvars.bind_contextvars(request_id=request_id,method=request.method,path=request.url.path);started=perf_counter()
        try:
            response=await call_next(request);status=response.status_code
            if status>=500:errors.add(1,{"method":request.method,"route":request.url.path})
        except Exception:
            status=500;errors.add(1,{"method":request.method,"route":request.url.path});log.exception("request_failed");raise
        finally:
            elapsed=(perf_counter()-started)*1000;latency.record(elapsed,{"method":request.method,"route":request.url.path,"status":status});log.info("request_complete",status=status,duration_ms=round(elapsed,2));structlog.contextvars.clear_contextvars()
        response.headers["X-Request-ID"]=request_id;response.headers["X-Content-Type-Options"]="nosniff";response.headers["X-Frame-Options"]="DENY";response.headers["Referrer-Policy"]="strict-origin-when-cross-origin";response.headers["Permissions-Policy"]="camera=(), microphone=(), geolocation=()";response.headers["Strict-Transport-Security"]="max-age=31536000; includeSubDomains";return response
