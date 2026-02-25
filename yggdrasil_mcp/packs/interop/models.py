from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Dict, Any
from datetime import datetime, timezone
import uuid

class FromObj(BaseModel):
    system: str
    instance: str
    user_id: str

class ToObj(BaseModel):
    target: Literal["auto", "claude", "codex", "gemini"]
    candidates: Optional[List[Literal["claude", "codex", "gemini"]]] = Field(default_factory=list)

class HopObj(BaseModel):
    count: int = Field(ge=0)
    max: int = Field(ge=0, le=8)
    path: List[str] = Field(default_factory=list)

class PolicyObj(BaseModel):
    tools: Literal["forbidden", "readonly", "allowed"] = "forbidden"
    network: Literal["forbidden", "allowed"] = "forbidden"
    redaction: Literal["strict", "balanced", "off"] = "strict"
    max_prompt_chars: int = Field(default=24000, ge=1000)
    max_output_chars: int = Field(default=24000, ge=1000)

class InputItem(BaseModel):
    type: Literal["text", "file_ref", "diff", "json"]
    name: Optional[str] = None
    content: str

class ResponseFormat(BaseModel):
    type: Literal["text", "json_schema"]
    schema_: Optional[Dict[str, Any]] = Field(None, alias="schema")

class RequestObj(BaseModel):
    instruction: str = Field(min_length=1)
    inputs: List[InputItem] = Field(default_factory=list)
    response_format: ResponseFormat = Field(default_factory=lambda: ResponseFormat(type="text"))

class IRPEnvelope(BaseModel):
    """
    Interop Relay Protocol version 1 (IRP/1) message envelope.
    """
    irp: Literal["1.0"] = "1.0"
    id: str = Field(default_factory=lambda: f"irp_{uuid.uuid4().hex[:16]}")
    ts: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    from_: FromObj = Field(alias="from")
    to: ToObj
    mode: Literal["A", "B", "C"] = "A" # A=Advisory, B=Planner, C=Reconciler
    hop: HopObj
    policy: PolicyObj = Field(default_factory=PolicyObj)
    context: Optional[Dict[str, Any]] = Field(default_factory=dict)
    request: RequestObj
    trace: Optional[Dict[str, Any]] = Field(default_factory=dict)

class IRPResponse(BaseModel):
    """Response payload matching IRP guidelines."""
    irp_id: str
    status: Literal["ok", "error"]
    provider: str
    output: str
    metrics: Dict[str, int] = Field(default_factory=dict) # e.g. latency_ms, tokens
