from fastapi import FastAPI
from opentelemetry import metrics,trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from app.core.db import engine
def configure_telemetry(app:FastAPI|None,service_name:str,endpoint:str|None)->None:
    resource=Resource.create({"service.name":service_name})
    tracer=TracerProvider(resource=resource)
    if endpoint:tracer.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint.rstrip("/")+"/v1/traces")))
    trace.set_tracer_provider(tracer)
    readers=[]
    if endpoint:readers.append(PeriodicExportingMetricReader(OTLPMetricExporter(endpoint=endpoint.rstrip("/")+"/v1/metrics")))
    metrics.set_meter_provider(MeterProvider(resource=resource,metric_readers=readers))
    if app is not None:FastAPIInstrumentor.instrument_app(app)
    SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine)
