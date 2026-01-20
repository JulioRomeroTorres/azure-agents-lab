"""
Exporter local para desarrollo/debug.

Exporta spans a archivos JSON en data_export/.
"""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Sequence

from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult


class LocalFileExporter(SpanExporter):
    """
    Exporta spans a archivos JSON locales.
    
    Cada trace se guarda en data_export/traces/{trace_id}.json
    """
    
    def __init__(self, output_dir: str = "data_export/traces"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        for span in spans:
            trace_id = format(span.context.trace_id, "032x")
            span_id = format(span.context.span_id, "016x")
            
            span_data = {
                "trace_id": trace_id,
                "span_id": span_id,
                "parent_span_id": format(span.parent.span_id, "016x") if span.parent else None,
                "name": span.name,
                "start_time": span.start_time,
                "end_time": span.end_time,
                "duration_ns": span.end_time - span.start_time if span.end_time else None,
                "status": {
                    "code": span.status.status_code.name,
                    "description": span.status.description,
                },
                "attributes": dict(span.attributes) if span.attributes else {},
                "events": [
                    {
                        "name": e.name,
                        "timestamp": e.timestamp,
                        "attributes": dict(e.attributes) if e.attributes else {},
                    }
                    for e in span.events
                ],
            }
            
            # Guardar por trace_id, append de spans
            file_path = self.output_dir / f"{trace_id}.json"
            
            existing = []
            if file_path.exists():
                with open(file_path, "r") as f:
                    existing = json.load(f)
            
            existing.append(span_data)
            
            with open(file_path, "w") as f:
                json.dump(existing, f, indent=2, default=str)
        
        return SpanExportResult.SUCCESS
    
    def shutdown(self) -> None:
        pass
    
    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return True


def create_exporter(output_dir: str = "data_export/traces") -> LocalFileExporter:
    """
    Crea exporter local.
    
    Args:
        output_dir: Directorio donde guardar los traces.
        
    Returns:
        LocalFileExporter configurado.
    """
    return LocalFileExporter(output_dir)
