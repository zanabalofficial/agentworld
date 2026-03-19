"""
OpenTelemetry instrumentation
"""

import os
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
import structlog

logger = structlog.get_logger(__name__)

_tracer = None


def init_telemetry():
    """Initialize OpenTelemetry"""
    global _tracer
    
    service_name = os.environ.get("OTEL_SERVICE_NAME", "agentworld-api")
    
    # Create resource
    resource = Resource.create({
        "service.name": service_name,
        "service.version": "1.0.0",
    })
    
    # Setup tracer provider
    provider = TracerProvider(resource=resource)
    
    # Add OTLP exporter
    otlp_endpoint = os.environ.get("OTLP_ENDPOINT", "localhost:4317")
    if otlp_endpoint:
        try:
            exporter = OTLPSpanExporter(endpoint=otlp_endpoint)
            processor = BatchSpanProcessor(exporter)
            provider.add_span_processor(processor)
        except Exception as e:
            logger.warning("otlp_export_failed", error=str(e))
    
    trace.set_tracer_provider(provider)
    _tracer = trace.get_tracer(__name__)
    
    logger.info("telemetry_initialized", service=service_name)


def shutdown_telemetry():
    """Shutdown OpenTelemetry"""
    # In production, flush and shutdown provider
    logger.info("telemetry_shutdown")


def get_tracer():
    """Get tracer instance"""
    return _tracer


class TracingContext:
    """Context manager for tracing"""
    
    def __init__(self, name: str, **attributes):
        self.name = name
        self.attributes = attributes
        self.span = None
    
    def __enter__(self):
        global _tracer
        if _tracer:
            self.span = _tracer.start_span(self.name)
            for key, value in self.attributes.items():
                self.span.set_attribute(key, value)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.span:
            if exc_type:
                self.span.set_attribute("error", True)
                self.span.set_attribute("error.message", str(exc_val))
            self.span.end()
