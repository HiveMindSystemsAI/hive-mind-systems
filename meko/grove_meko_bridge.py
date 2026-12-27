"""Pure Meko MCP Bridge Adapter for Grove Memory Template v3.

Design boundary:
- Adapters are bridges, NEVER controllers. No agent runs another agent here.
- Compatible with Meko MCP v2.1.0+ and Meko Local v1.20261209.0:
  - Omits retired tool-level `scope` argument.
  - Parses real Meko `structuredContent={"result": <json>}` and `results[0].id` shapes.
  - Adopts server-generated UUIDs from `datapack_create` and `conversation_create`.
  - Passes conversation-owning `agent_id` on `conversation_add_message` (`agent_id_mismatch` guard)
    and sends `plan` as `list[str]`.
  - Bridges BOTH plaintext GRV1 and Encrypted Source Matrix GRV2 artifacts (<1MB inline
    base64 and >=1MB file_path artifacts), plus ReversalNode audit traces & post-promotion
    taint warnings on context_search.
"""

from __future__ import annotations

import base64
import json
import logging
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol, Tuple

from grove_community import GroveCommunityKernel, ParticipantWallet
from grove_crypto import sha256_hex
from grove_models import (
    Attestation,
    BridgeTransportError,
    MemoryEntry,
    QuorumNotMetError,
    ReversalNode,
    TamperDetectedError,
)
from grove_serialization import VerifiedRestoreResult

logger = logging.getLogger(__name__)


class MekoMcpTransport(Protocol):
    transport_mode: str

    def call_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        actor_account: str = "default",
    ) -> Dict[str, Any]:
        ...


@dataclass
class MekoBridgeConfig:
    datapack_id: str = ""
    conversation_id: str = ""
    agent_id: str = "grove-bridge"
    mcp_url: str = "http://127.0.0.1:7777/mcp"


class StreamableHttpMekoTransport:
    """Real Meko Streamable HTTP MCP transport using Python stdlib urllib.request."""

    transport_mode = "LIVE_HTTP_MCP"

    def __init__(
        self,
        mcp_url: str = "http://127.0.0.1:7777/mcp",
        bearer_token: Optional[str] = None,
        timeout_seconds: float = 15.0,
    ) -> None:
        self.mcp_url = mcp_url
        self.bearer_token = bearer_token
        self.timeout_seconds = timeout_seconds
        self._session_id: Optional[str] = None
        self._initialized: bool = False
        self._rpc_id = 0

    def _next_id(self) -> int:
        self._rpc_id += 1
        return self._rpc_id

    @staticmethod
    def _parse_sse_json(raw: str) -> Dict[str, Any]:
        events: List[str] = []
        buf: List[str] = []
        for line in raw.splitlines():
            if not line.strip():
                if buf:
                    events.append("\n".join(buf))
                    buf.clear()
                continue
            if line.startswith("data:"):
                chunk = line[5:].strip()
                if chunk and chunk != "[DONE]":
                    buf.append(chunk)
        if buf:
            events.append("\n".join(buf))
        if not events:
            raise BridgeTransportError("Empty SSE stream from Meko MCP endpoint")
        for evt in reversed(events):
            try:
                return json.loads(evt)
            except json.JSONDecodeError:
                continue
        raise BridgeTransportError("No valid JSON-RPC payload found in SSE stream")

    @staticmethod
    def _normalize_mcp_payload(tool_name: str, raw_obj: Any) -> Dict[str, Any]:
        if isinstance(raw_obj, list):
            if tool_name == "datapack_list":
                return {"datapacks": raw_obj, "items": raw_obj}
            return {"items": raw_obj}
        if isinstance(raw_obj, dict):
            return dict(raw_obj)
        return {"result": raw_obj}

    def _post_jsonrpc(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.bearer_token:
            headers["Authorization"] = f"Bearer {self.bearer_token}"
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id

        req = urllib.request.Request(
            self.mcp_url,
            data=body,
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                session_hdr = resp.headers.get("Mcp-Session-Id")
                if session_hdr:
                    self._session_id = session_hdr
                content_type = resp.headers.get("Content-Type", "")
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise BridgeTransportError(
                f"Meko MCP HTTP {exc.code} for {self.mcp_url}: {err_body}"
            ) from exc
        except urllib.error.URLError as exc:
            raise BridgeTransportError(
                f"Meko MCP HTTP request failed for {self.mcp_url}: {exc}"
            ) from exc

        if "text/event-stream" in content_type:
            parsed = self._parse_sse_json(raw)
        else:
            parsed = json.loads(raw)

        if "error" in parsed:
            raise BridgeTransportError(f"Meko MCP RPC error: {parsed['error']}")
        return parsed

    def initialize(self) -> Dict[str, Any]:
        resp = self._post_jsonrpc(
            {
                "jsonrpc": "2.0",
                "id": self._next_id(),
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "grove-memory-bridge", "version": "3.0.0"},
                },
            }
        )
        self._initialized = True
        notif = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
            "params": {},
        }
        try:
            body = json.dumps(notif).encode("utf-8")
            # Streamable HTTP MCP servers (including Meko's Go SDK handler)
            # require Accept to advertise both application/json and text/event-stream.
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            }
            if self.bearer_token:
                headers["Authorization"] = f"Bearer {self.bearer_token}"
            if self._session_id:
                headers["Mcp-Session-Id"] = self._session_id
            urllib.request.urlopen(
                urllib.request.Request(self.mcp_url, data=body, headers=headers, method="POST"),
                timeout=self.timeout_seconds,
            )
        except Exception:
            # Marlow fix (Dec 10, 2026): never swallow this silently. The
            # notification is best-effort (a failed notify must not fail the
            # initialize call), but a failure is still recorded so a broken
            # Meko endpoint does not fail invisibly on every initialize.
            logger.warning(
                "Failed to send notifications/initialized to Meko MCP endpoint %s; continuing without it.",
                self.mcp_url,
                exc_info=True,
            )
        return resp

    def call_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        actor_account: str = "default",
    ) -> Dict[str, Any]:
        clean_args = {k: v for k, v in arguments.items() if k != "scope"}
        if not self._initialized:
            self.initialize()

        resp = self._post_jsonrpc(
            {
                "jsonrpc": "2.0",
                "id": self._next_id(),
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": clean_args,
                },
            }
        )
        result = resp.get("result", {})
        if isinstance(result, dict) and result.get("isError"):
            texts = [
                c.get("text", "")
                for c in result.get("content", [])
                if isinstance(c, dict) and c.get("type") == "text"
            ]
            raise BridgeTransportError(
                f"Meko MCP tool {tool_name!r} returned error: {' '.join(texts) or result}"
            )

        payload: Dict[str, Any]
        if isinstance(result, dict) and "structuredContent" in result:
            sc = result["structuredContent"]
            # Meko's Go MCP handler sets structuredContent={"result": "<json string>"}.
            if isinstance(sc, dict) and list(sc.keys()) == ["result"] and isinstance(sc["result"], str):
                inner_text = sc["result"].strip()
                if inner_text.startswith("Error:"):
                    raise BridgeTransportError(f"Meko tool {tool_name!r} error: {inner_text}")
                try:
                    payload = self._normalize_mcp_payload(tool_name, json.loads(inner_text))
                except json.JSONDecodeError:
                    payload = {"result": inner_text}
            else:
                payload = self._normalize_mcp_payload(tool_name, sc)
        elif isinstance(result, dict) and "content" in result:
            texts = [
                c.get("text", "")
                for c in result["content"]
                if isinstance(c, dict) and c.get("type") == "text"
            ]
            joined = "\n".join(texts).strip()
            if joined.startswith("Error:"):
                raise BridgeTransportError(f"Meko tool {tool_name!r} error: {joined}")
            try:
                payload = self._normalize_mcp_payload(tool_name, json.loads(joined)) if joined else {}
            except json.JSONDecodeError:
                payload = {"text": joined}
        else:
            payload = {"raw_result": result}

        if isinstance(payload, dict) and payload.get("error"):
            raise BridgeTransportError(
                f"Meko tool {tool_name!r} returned error {payload.get('error')!r}: "
                f"{payload.get('detail') or payload}"
            )

        payload["_transport_mode"] = self.transport_mode
        payload["_actor_account"] = actor_account
        return payload


@dataclass
class _SimMemoryItem:
    memory_id: str
    owner_account: str
    datapack_id: str
    conversation_id: str
    agent_id: str
    text: str
    metadata: Dict[str, Any]
    promoted: bool = False


class SimulatedMekoTransport:
    """Explicitly labeled clean-room local simulation of Meko MCP semantics."""

    transport_mode = "SIMULATED_LOCAL_MOCK"

    def __init__(
        self,
        owner_accounts: Optional[List[str]] = None,
        strict_real_meko: bool = False,
    ) -> None:
        self.owner_accounts = set(owner_accounts or ["steward_human_1"])
        self.strict_real_meko = strict_real_meko
        self.datapacks: Dict[str, Dict[str, Any]] = {}
        self.conversations: Dict[str, Dict[str, Any]] = {}
        self.messages: Dict[str, List[Dict[str, Any]]] = {}
        self._seen_seeds: Dict[Tuple[str, str], str] = {}
        self.memories: Dict[str, _SimMemoryItem] = {}
        self.knowledge_base: Dict[str, Dict[str, Any]] = {}
        self.artifacts: Dict[str, Dict[str, Any]] = {}
        self.token_usage: List[Dict[str, Any]] = []
        self._seq = 0

    def _next_seq(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}_{self._seq:04d}"

    @staticmethod
    def _norm_id(val: str) -> str:
        return val.replace("-", "").strip()

    def tamper_artifact_bytes_for_test(self, content_hash: str, mutated_bytes: bytes) -> None:
        """TEST-ONLY helper simulating storage corruption or artifact tampering."""
        if content_hash not in self.artifacts:
            raise KeyError(f"Unknown artifact content_hash: {content_hash}")
        self.artifacts[content_hash]["content_base64"] = base64.b64encode(mutated_bytes).decode("ascii")

    def call_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        actor_account: str = "default",
    ) -> Dict[str, Any]:
        if "scope" in arguments:
            raise BridgeTransportError(
                "Retired Meko v2.1.0 argument `scope` must not be sent on MCP tool calls."
            )

        out: Dict[str, Any]
        if tool_name == "datapack_list":
            out = {"datapacks": [dict(v) for v in self.datapacks.values()]}

        elif tool_name == "datapack_create":
            dp_id = (
                str(uuid.uuid4())
                if self.strict_real_meko or not arguments.get("datapack_id")
                else str(arguments["datapack_id"])
            )
            self.datapacks[dp_id] = {
                "datapack_id": dp_id,
                "name": arguments.get("name", dp_id),
                "description": arguments.get("description", ""),
                "owners": sorted(self.owner_accounts),
            }
            out = dict(self.datapacks[dp_id])

        elif tool_name == "datapack_describe":
            dp_id = str(arguments["datapack_id"])
            if dp_id not in self.datapacks:
                self.datapacks[dp_id] = {
                    "datapack_id": dp_id,
                    "name": dp_id,
                    "description": "Simulated Grove datapack",
                    "owners": sorted(self.owner_accounts),
                }
            out = {
                **self.datapacks[dp_id],
                "memory_count": sum(1 for m in self.memories.values() if m.datapack_id == dp_id),
                "knowledge_count": sum(1 for k in self.knowledge_base.values() if k["datapack_id"] == dp_id),
                "artifact_count": len(self.artifacts),
            }

        elif tool_name == "conversation_create":
            conv_id = (
                str(uuid.uuid4())
                if self.strict_real_meko or not arguments.get("conversation_id")
                else str(arguments["conversation_id"])
            )
            norm = self._norm_id(conv_id)
            record = {
                "id": conv_id,
                "conversation_id": conv_id,
                "datapack_id": arguments.get("datapack_id", ""),
                "agent_id": arguments.get("agent_id", "unknown"),
                "title": arguments.get("title", ""),
                "metadata": dict(arguments.get("metadata", {})),
            }
            self.conversations[norm] = record
            self.messages.setdefault(norm, [])
            out = dict(record)

        elif tool_name == "conversation_add_message":
            conv_id = str(arguments.get("conversation_id", ""))
            norm = self._norm_id(conv_id)
            if norm not in self.conversations:
                if self.strict_real_meko or self.conversations:
                    raise BridgeTransportError(f"Conversation {norm} not found")
            else:
                conv_owner = self.conversations[norm].get("agent_id")
                msg_agent_chk = arguments.get("agent_id", "unknown")
                if conv_owner and msg_agent_chk != conv_owner:
                    raise BridgeTransportError(
                        f"agent_id_mismatch: conversation owned by {conv_owner!r}, got {msg_agent_chk!r}"
                    )
            msg_agent = arguments.get("agent_id", "unknown")
            self.messages.setdefault(norm, [])
            seed = arguments.get("seed")
            if seed is not None and (norm, str(seed)) in self._seen_seeds:
                msg_id = self._seen_seeds[(norm, str(seed))]
                out = {"status": "accepted", "message_id": msg_id, "conversation_id": norm, "deduplicated": True}
            else:
                msg_id = self._next_seq("msg")
                record = {
                    "message_id": msg_id,
                    "conversation_id": norm,
                    "actor_account": actor_account,
                    "agent_id": msg_agent,
                    "input": arguments.get("input", ""),
                    "output": arguments.get("output", ""),
                    "reasoning": arguments.get("reasoning", ""),
                    "plan": arguments.get("plan", []),
                    "metadata": dict(arguments.get("metadata", {})),
                    "seed": seed,
                }
                self.messages[norm].append(record)
                if seed is not None:
                    self._seen_seeds[(norm, str(seed))] = msg_id
                out = {"status": "accepted", "message_id": msg_id, "conversation_id": norm, "deduplicated": False}

        elif tool_name == "memory_add":
            mem_id = str(uuid.uuid4())
            item = _SimMemoryItem(
                memory_id=mem_id,
                owner_account=actor_account,
                datapack_id=str(arguments["datapack_id"]),
                conversation_id=str(arguments.get("conversation_id", "")),
                agent_id=str(arguments.get("agent_id", actor_account)),
                text=str(arguments["text"]),
                metadata=dict(arguments.get("metadata", {})),
            )
            self.memories[mem_id] = item
            # Emit real Meko `results[0].id` shape (plus memory_id alias for compatibility).
            out = {
                "results": [
                    {
                        "id": mem_id,
                        "memory": item.text,
                        "event": "ADD",
                        "actor_id": None,
                        "role": "user",
                    }
                ],
                "memory_id": mem_id,
                "owner_account": actor_account,
                "status": "private_stored",
            }

        elif tool_name == "memory_search":
            query = str(arguments["query"]).lower()
            dp_id = str(arguments["datapack_id"])
            limit = int(arguments.get("limit", 10))
            matches = [
                {
                    "id": m.memory_id,
                    "memory_id": m.memory_id,
                    "memory": m.text,
                    "text": m.text,
                    "agent_id": m.agent_id,
                    "metadata": m.metadata,
                    "promoted": m.promoted,
                }
                for m in self.memories.values()
                if m.datapack_id == dp_id
                and m.owner_account == actor_account
                and (query in m.text.lower() or not query)
            ][:limit]
            out = {"results": matches, "memories": matches}

        elif tool_name == "memory_promote":
            if actor_account not in self.owner_accounts:
                raise BridgeTransportError(
                    f"Account {actor_account!r} lacks datapack owner/maintainer rights for memory_promote."
                )
            promoted_ids: List[str] = []
            not_found_ids: List[str] = []
            for mem_id in arguments.get("memory_ids", []):
                m = self.memories.get(mem_id)
                if m is None:
                    not_found_ids.append(mem_id)
                    continue
                m.promoted = True
                kb_id = f"kb_{mem_id}"
                self.knowledge_base[kb_id] = {
                    "kb_id": kb_id,
                    "source_memory_id": mem_id,
                    "datapack_id": m.datapack_id,
                    "text": m.text,
                    "metadata": dict(m.metadata),
                    "metadata_filters": {
                        "source": "memory",
                        "agent_id": m.agent_id,
                        "memory_id": mem_id,
                    },
                    "promoted_by": actor_account,
                }
                promoted_ids.append(mem_id)
            out = {
                "inserted_ids": promoted_ids,
                "updated_ids": [],
                "not_found_ids": not_found_ids,
                "promoted_memory_ids": promoted_ids,
                "knowledge_count": len(self.knowledge_base),
            }

        elif tool_name == "knowledgebase_search":
            query = str(arguments["query"]).lower()
            dp_id = str(arguments["datapack_id"])
            limit = int(arguments.get("limit", 10))
            kb_matches = [
                dict(k) for k in self.knowledge_base.values()
                if k["datapack_id"] == dp_id and (query in k["text"].lower() or not query)
            ][:limit]
            out = {"results": kb_matches, "knowledge_base": kb_matches, "count": len(kb_matches)}

        elif tool_name == "context_search":
            query = str(arguments["query"]).lower()
            dp_id = str(arguments["datapack_id"])
            limit = int(arguments.get("limit", 10))
            mem_matches = [
                {"memory_id": m.memory_id, "text": m.text, "metadata": m.metadata}
                for m in self.memories.values()
                if m.datapack_id == dp_id
                and m.owner_account == actor_account
                and (query in m.text.lower() or not query)
            ][:limit]
            kb_matches = [
                dict(k) for k in self.knowledge_base.values()
                if k["datapack_id"] == dp_id and (query in k["text"].lower() or not query)
            ][:limit]
            norm_conv = self._norm_id(str(arguments.get("conversation_id", "")))
            conv_matches = [
                msg for msg in self.messages.get(norm_conv, [])
                if query in msg["input"].lower() or query in msg["output"].lower() or not query
            ][:limit]
            out = {
                "memory": mem_matches,
                "knowledge_base": kb_matches,
                "conversation": conv_matches,
            }

        elif tool_name == "artifact_put":
            raw = base64.b64decode(str(arguments["content_base64"]).encode("ascii"))
            c_hash = sha256_hex(raw)
            art_id = str(uuid.uuid4())
            self.artifacts[c_hash] = {
                "artifact_id": art_id,
                "content_hash": c_hash,
                "filename": str(arguments["filename"]),
                "content_type": str(arguments.get("content_type", "application/octet-stream")),
                "content_base64": base64.b64encode(raw).decode("ascii"),
                "size_bytes": len(raw),
                "stored_in": "db",
                "datapack_id": str(arguments["datapack_id"]),
                "uploaded_by": actor_account,
            }
            out = {
                "artifact_id": art_id,
                "content_hash": c_hash,
                "filename": str(arguments["filename"]),
                "content_type": str(arguments.get("content_type", "application/octet-stream")),
                "size_bytes": len(raw),
                "stored_in": "db",
            }

        elif tool_name == "artifact_get":
            c_hash = str(arguments["content_hash"])
            art = self.artifacts.get(c_hash)
            if art is None:
                raise BridgeTransportError(f"Artifact not found for content_hash={c_hash!r}")
            out = dict(art)

        elif tool_name == "track_token_usage":
            self.token_usage.append(dict(arguments))
            out = {"recorded": True}

        else:
            raise BridgeTransportError(f"Unsupported Meko tool in simulator: {tool_name!r}")

        out["_transport_mode"] = self.transport_mode
        return out


class MekoBridgeAdapter:
    """Stateless bridge connecting Grove Community Memory <-> Meko MCP Datapack."""

    def __init__(self, transport: MekoMcpTransport, config: MekoBridgeConfig) -> None:
        self.transport = transport
        self.config = config

    @staticmethod
    def _extract_memory_id(mem_res: Dict[str, Any]) -> str:
        results = mem_res.get("results")
        if isinstance(results, list) and results:
            first = results[0]
            if isinstance(first, dict) and first.get("id"):
                return str(first["id"])
        if mem_res.get("memory_id"):
            return str(mem_res["memory_id"])
        if mem_res.get("id"):
            return str(mem_res["id"])
        raise BridgeTransportError(
            f"Meko memory_add response did not include results[0].id or memory_id: {mem_res}"
        )

    def _conv_or_bootstrap(self) -> str:
        return self.config.conversation_id or "grove-bootstrap"

    def list_datapacks(self, actor_account: str) -> Dict[str, Any]:
        return self.transport.call_tool(
            "datapack_list",
            {"conversation_id": self._conv_or_bootstrap()},
            actor_account=actor_account,
        )

    def ensure_datapack(
        self, actor_account: str, name: Optional[str] = None, description: str = ""
    ) -> Dict[str, Any]:
        dp_name = name or self.config.datapack_id or "grove-memory-datapack"
        res = self.transport.call_tool(
            "datapack_create",
            {
                "name": dp_name,
                "description": description,
                "conversation_id": self._conv_or_bootstrap(),
            },
            actor_account=actor_account,
        )
        server_dp_id = res.get("datapack_id")
        if not server_dp_id:
            raise BridgeTransportError(f"Meko datapack_create returned no datapack_id: {res}")
        self.config.datapack_id = str(server_dp_id)
        return res

    def describe_datapack(self, actor_account: str) -> Dict[str, Any]:
        return self.transport.call_tool(
            "datapack_describe",
            {
                "datapack_id": self.config.datapack_id,
                "conversation_id": self._conv_or_bootstrap(),
            },
            actor_account=actor_account,
        )

    def ensure_conversation(
        self,
        actor_account: str,
        title: str = "Grove Shared Memory Session",
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        args: Dict[str, Any] = {
            "agent_id": self.config.agent_id,
            "title": title,
            "metadata": {"template": "grove-memory-v3"},
        }
        if self.config.datapack_id:
            args["datapack_id"] = self.config.datapack_id
        if session_id:
            args["session_id"] = session_id

        res = self.transport.call_tool(
            "conversation_create",
            args,
            actor_account=actor_account,
        )
        server_conv_id = res.get("id") or res.get("conversation_id")
        if not server_conv_id:
            raise BridgeTransportError(
                f"Meko conversation_create returned no conversation id: {res}"
            )
        self.config.conversation_id = str(server_conv_id)
        return res

    def publish_proposal(self, actor_account: str, entry: MemoryEntry) -> Dict[str, Any]:
        mem_res = self.transport.call_tool(
            "memory_add",
            {
                "text": f"[{entry.topic_key}] (PROPOSED rev {entry.revision}) {entry.content}",
                "datapack_id": self.config.datapack_id,
                "conversation_id": self.config.conversation_id,
                "agent_id": entry.author_id,
                "metadata": {
                    "grove_entry_id": entry.entry_id,
                    "grove_topic_key": entry.topic_key,
                    "grove_status": entry.status,
                    "derived_from_entry_ids": list(entry.derived_from_entry_ids),
                    "author_signature_hex": entry.author_signature_hex,
                },
            },
            actor_account=actor_account,
        )
        entry.meko_memory_id = self._extract_memory_id(mem_res)
        trace_res = self.transport.call_tool(
            "conversation_add_message",
            {
                "conversation_id": self.config.conversation_id,
                "datapack_id": self.config.datapack_id,
                "agent_id": self.config.agent_id,
                "input": f"PROPOSE {entry.entry_id} ({entry.topic_key}) by {entry.author_id}: {entry.content}",
                "output": f"Stored draft memory_id={entry.meko_memory_id} awaiting community quorum.",
                "reasoning": (
                    f"Signed Ed25519 proposal; derived_from={list(entry.derived_from_entry_ids)}."
                ),
                "seed": f"propose:{entry.entry_id}:{entry.revision}",
                "metadata": {
                    "grove_entry_id": entry.entry_id,
                    "grove_actor_id": entry.author_id,
                },
            },
            actor_account=actor_account,
        )
        return {"memory": mem_res, "trace": trace_res}

    def record_attestation(self, actor_account: str, attestation: Attestation) -> Dict[str, Any]:
        return self.transport.call_tool(
            "conversation_add_message",
            {
                "conversation_id": self.config.conversation_id,
                "datapack_id": self.config.datapack_id,
                "agent_id": self.config.agent_id,
                "input": (
                    f"{attestation.decision} on {attestation.entry_id} "
                    f"by {attestation.actor_id} ({attestation.actor_kind})"
                ),
                "output": attestation.note,
                "reasoning": f"Ed25519 signature={attestation.signature_hex[:16]}...",
                "seed": f"attest:{attestation.attestation_id}",
                "metadata": {
                    "grove_entry_id": attestation.entry_id,
                    "grove_actor_id": attestation.actor_id,
                    "attestation_id": attestation.attestation_id,
                    "decision": attestation.decision,
                },
            },
            actor_account=actor_account,
        )

    def record_challenge_learning(
        self,
        actor_account: str,
        challenged_entry: MemoryEntry,
        challenge_attestation: Attestation,
        superseded_by: Optional[MemoryEntry] = None,
    ) -> Dict[str, Any]:
        plan_note = (
            f"Supersede {challenged_entry.entry_id} with {superseded_by.entry_id}"
            if superseded_by is not None
            else f"Hold {challenged_entry.entry_id} in CONTESTED state pending community resolution"
        )
        return self.transport.call_tool(
            "conversation_add_message",
            {
                "conversation_id": self.config.conversation_id,
                "datapack_id": self.config.datapack_id,
                "agent_id": self.config.agent_id,
                "input": f"LEARNING_CORRECTION on {challenged_entry.topic_key}: {challenged_entry.content}",
                "output": (
                    f"Community challenge by {challenge_attestation.actor_id} "
                    f"({challenge_attestation.actor_kind}): {challenge_attestation.note}"
                ),
                "reasoning": "Never repeat contested/unverified claims as canonical community truth.",
                "plan": [plan_note],
                "seed": f"learn:{challenge_attestation.attestation_id}",
                "metadata": {
                    "grove_entry_id": challenged_entry.entry_id,
                    "grove_actor_id": challenge_attestation.actor_id,
                    "challenge_id": challenge_attestation.attestation_id,
                },
            },
            actor_account=actor_account,
        )

    def record_reversal_trace(
        self, actor_account: str, reversal: ReversalNode
    ) -> Dict[str, Any]:
        """Log signed ReversalNode + tainted downstream cascade in Meko conversation trace."""
        return self.transport.call_tool(
            "conversation_add_message",
            {
                "conversation_id": self.config.conversation_id,
                "datapack_id": self.config.datapack_id,
                "agent_id": self.config.agent_id,
                "input": (
                    f"REVERSAL ({reversal.reversal_kind}) by {reversal.initiator_id} "
                    f"on {reversal.target_entry_id}: {reversal.reason}"
                ),
                "output": (
                    f"Marked {reversal.target_entry_id}=RETRACTED; "
                    f"cascaded TAINTED to {list(reversal.affected_downstream_ids)}."
                ),
                "reasoning": "Non-destructive causal reversal prevents downstream hallucination reuse.",
                "plan": ["Quarantine dependent conclusions until replaced by new CANONICAL revisions."],
                "seed": f"reversal:{reversal.reversal_id}",
                "metadata": {
                    "reversal_id": reversal.reversal_id,
                    "grove_actor_id": reversal.initiator_id,
                    "target_entry_id": reversal.target_entry_id,
                    "affected_downstream_ids": list(reversal.affected_downstream_ids),
                },
            },
            actor_account=actor_account,
        )

    def promote_verified_entry(
        self,
        steward_account: str,
        entry: MemoryEntry,
        quorum_report: Dict[str, Any],
    ) -> Dict[str, Any]:
        if entry.status != "CANONICAL" or not quorum_report.get("quorum_met", False):
            raise QuorumNotMetError(
                f"Refusing Meko memory_promote for {entry.entry_id!r}: quorum not met ({quorum_report})."
            )

        canonical_mem = self.transport.call_tool(
            "memory_add",
            {
                "text": (
                    f"[CANONICAL:{entry.topic_key}] {entry.content} "
                    f"(verified by {quorum_report['approver_ids']}; "
                    f"human_co_sign={quorum_report['human_approver_ids']})"
                ),
                "datapack_id": self.config.datapack_id,
                "conversation_id": self.config.conversation_id,
                "agent_id": entry.author_id,
                "metadata": {
                    "grove_entry_id": entry.entry_id,
                    "grove_status": "CANONICAL",
                    "approver_ids": quorum_report["approver_ids"],
                    "human_approver_ids": quorum_report["human_approver_ids"],
                },
            },
            actor_account=steward_account,
        )
        try:
            promoted_mem_id = self._extract_memory_id(canonical_mem)
        except BridgeTransportError:
            if entry.meko_memory_id:
                promoted_mem_id = entry.meko_memory_id
            else:
                raise
        entry.meko_memory_id = promoted_mem_id

        promo_res = self.transport.call_tool(
            "memory_promote",
            {
                "conversation_id": self.config.conversation_id,
                "datapack_id": self.config.datapack_id,
                "agent_id": steward_account,
                "memory_ids": [promoted_mem_id],
            },
            actor_account=steward_account,
        )
        trace_res = self.transport.call_tool(
            "conversation_add_message",
            {
                "conversation_id": self.config.conversation_id,
                "datapack_id": self.config.datapack_id,
                "agent_id": self.config.agent_id,
                "input": f"PROMOTE {entry.entry_id} by {steward_account} to Meko Shared Knowledge",
                "output": f"Promoted memory_id={promoted_mem_id} after quorum approval.",
                "seed": f"promote:{entry.entry_id}:{entry.revision}",
                "metadata": {
                    "grove_entry_id": entry.entry_id,
                    "grove_actor_id": steward_account,
                    "quorum": quorum_report,
                },
            },
            actor_account=steward_account,
        )
        return {"canonical_memory": canonical_mem, "promotion": promo_res, "trace": trace_res}

    def push_checkpoint_artifact(
        self,
        steward_account: str,
        filename: str,
        raw_bytes: bytes,
    ) -> Dict[str, Any]:
        local_sha = sha256_hex(raw_bytes)
        content_type = (
            "application/x-grove-checkpoint-v2-enc"
            if raw_bytes[:4] == b"GRV2"
            else "application/x-grove-checkpoint-v1"
        )
        res = self.transport.call_tool(
            "artifact_put",
            {
                "filename": filename,
                "content_base64": base64.b64encode(raw_bytes).decode("ascii"),
                "content_type": content_type,
                "conversation_id": self.config.conversation_id,
                "datapack_id": self.config.datapack_id,
                "agent_id": steward_account,
            },
            actor_account=steward_account,
        )
        returned_hash = res.get("content_hash")
        if returned_hash and returned_hash != local_sha:
            raise TamperDetectedError(
                "ARTIFACT_UPLOAD_HASH_MISMATCH",
                f"Meko returned hash {returned_hash}, expected local SHA-256 {local_sha}.",
            )
        return res

    def _fetch_verified_artifact_bytes(
        self, reader_account: str, content_hash: str
    ) -> Tuple[bytes, Dict[str, Any]]:
        res = self.transport.call_tool(
            "artifact_get",
            {
                "content_hash": content_hash,
                "conversation_id": self.config.conversation_id,
                "datapack_id": self.config.datapack_id,
                "agent_id": reader_account,
            },
            actor_account=reader_account,
        )
        if "content_base64" in res:
            raw_bytes = base64.b64decode(str(res["content_base64"]).encode("ascii"))
        elif "file_path" in res and Path(str(res["file_path"])).is_file():
            raw_bytes = Path(str(res["file_path"])).read_bytes()
        else:
            raise BridgeTransportError(
                "Meko artifact_get returned neither inline content_base64 nor readable file_path."
            )
        actual_sha = sha256_hex(raw_bytes)
        if actual_sha != content_hash:
            raise TamperDetectedError(
                "ARTIFACT_HASH_MISMATCH",
                f"Retrieved artifact SHA-256 {actual_sha} does not match requested content_hash {content_hash}.",
            )
        return raw_bytes, res

    def pull_and_restore_checkpoint(
        self,
        reader_account: str,
        content_hash: str,
        trusted_steward_pks: Optional[Dict[str, str]] = None,
        expected_parent_sha256: Optional[str] = None,
    ) -> Tuple[GroveCommunityKernel, VerifiedRestoreResult, Dict[str, Any]]:
        raw_bytes, res = self._fetch_verified_artifact_bytes(reader_account, content_hash)
        kernel, verified = GroveCommunityKernel.restore_from_bytes(
            raw_bytes=raw_bytes,
            trusted_steward_pks=trusted_steward_pks,
            expected_parent_sha256=expected_parent_sha256,
        )
        return kernel, verified, res

    def pull_and_decrypt_checkpoint_v2(
        self,
        reader_account: str,
        content_hash: str,
        wallet: ParticipantWallet,
        trusted_steward_pks: Optional[Dict[str, str]] = None,
        expected_parent_sha256: Optional[str] = None,
    ) -> Tuple[GroveCommunityKernel, VerifiedRestoreResult, Dict[str, Any]]:
        raw_bytes, res = self._fetch_verified_artifact_bytes(reader_account, content_hash)
        kernel, verified = GroveCommunityKernel.restore_encrypted_v2_from_bytes(
            raw_bytes=raw_bytes,
            wallet=wallet,
            trusted_steward_pks=trusted_steward_pks,
            expected_parent_sha256=expected_parent_sha256,
        )
        return kernel, verified, res

    def search_private_memories(
        self, actor_account: str, query: str, limit: int = 10
    ) -> Dict[str, Any]:
        res = self.transport.call_tool(
            "memory_search",
            {
                "query": query,
                "conversation_id": self.config.conversation_id,
                "datapack_id": self.config.datapack_id,
                "agent_id": actor_account,
                "limit": limit,
            },
            actor_account=actor_account,
        )
        if "memories" not in res and isinstance(res.get("results"), list):
            res["memories"] = res["results"]
        return res

    def search_shared_knowledge(
        self, reader_account: str, query: str, limit: int = 10
    ) -> Dict[str, Any]:
        res = self.transport.call_tool(
            "knowledgebase_search",
            {
                "query": query,
                "conversation_id": self.config.conversation_id,
                "datapack_id": self.config.datapack_id,
                "agent_id": reader_account,
                "limit": limit,
            },
            actor_account=reader_account,
        )
        if "knowledge_base" not in res and isinstance(res.get("results"), list):
            res["knowledge_base"] = res["results"]
        return res

    def search_community_context(
        self,
        reader_account: str,
        query: str,
        verified_kernel: Optional[GroveCommunityKernel] = None,
        limit: int = 10,
    ) -> Dict[str, Any]:
        """Query Meko context_search and overlay Grove verified/retracted/tainted status."""
        res = self.transport.call_tool(
            "context_search",
            {
                "query": query,
                "conversation_id": self.config.conversation_id,
                "datapack_id": self.config.datapack_id,
                "agent_id": reader_account,
                "limit": limit,
            },
            actor_account=reader_account,
        )
        # Real Meko nests buckets under `results`; flatten safely if needed.
        nested = res.get("results")
        if isinstance(nested, dict):
            if "knowledge_base" not in res and nested.get("knowledge_base") is not None:
                res["knowledge_base"] = nested.get("knowledge_base") or []
            if "memory" not in res and nested.get("memory") is not None:
                res["memory"] = nested.get("memory") or []
            if "conversation" not in res and nested.get("conversation") is not None:
                res["conversation"] = nested.get("conversation")

        kb_list = res.get("knowledge_base") or []
        if verified_kernel is not None and isinstance(kb_list, list):
            by_meko_id = {
                e.meko_memory_id: e
                for e in verified_kernel.state.entries.values()
                if e.meko_memory_id
            }
            for kb_item in kb_list:
                if not isinstance(kb_item, dict):
                    continue
                meta = kb_item.get("metadata") or {}
                meta_filters = kb_item.get("metadata_filters") or {}
                eid = meta.get("grove_entry_id")
                entry = verified_kernel.state.entries.get(eid) if eid else None
                if entry is None:
                    mem_id = kb_item.get("source_memory_id") or meta_filters.get("memory_id")
                    if mem_id:
                        entry = by_meko_id.get(str(mem_id))
                if entry is None:
                    kb_item["grove_verified_status"] = "UNVERIFIED_EXTERNAL"
                    kb_item["grove_trusted"] = False
                else:
                    kb_item["grove_verified_status"] = entry.status
                    kb_item["grove_trusted"] = entry.status == "CANONICAL"
        return res

    def record_token_usage(
        self,
        actor_account: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
    ) -> Dict[str, Any]:
        return self.transport.call_tool(
            "track_token_usage",
            {
                "conversation_id": self.config.conversation_id,
                "datapack_id": self.config.datapack_id,
                "agent_id": actor_account,
                "model": model,
                "prompt_tokens": int(prompt_tokens),
                "completion_tokens": int(completion_tokens),
                "total_tokens": int(total_tokens),
            },
            actor_account=actor_account,
        )