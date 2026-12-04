"""Credential-free, fixed Responses test peer. Never uses a model or real provider."""
import json
import re
import hashlib


class ScriptedProvider:
    """Pure request/response sequence; transport belongs to the conformance runner."""

    def __init__(self, command, root, run_id, *, final_result=None, closed_pair=False):
        self.command = command
        self.root = root
        self.run_id = run_id
        self.inventory = None
        self.inventory_sha256 = None
        self.steps = None
        self.index = 0
        self.completed = False
        self.outputs = []
        self.final_result = final_result
        self.closed_pair = closed_pair

    @staticmethod
    def inventory_of(tools):
        if not isinstance(tools, list) or not tools or len(tools) > 32:
            raise ValueError("Missing or unbounded tool inventory")
        entries = {}

        def visit(items, namespace=None):
            for item in items:
                if not isinstance(item, dict):
                    raise ValueError("Malformed tool inventory")
                kind, name = item.get("type"), item.get("name")
                if kind == "namespace" and name == "functions" and namespace is None:
                    nested = item.get("tools")
                    if not isinstance(nested, list) or not nested:
                        raise ValueError("Empty tool namespace")
                    visit(nested, name)
                    continue
                # One command surface, optional separately exercised patch tool, and
                # in-memory planning only. No MCP/deferred/opaque/hosted surfaces.
                allowed = {"exec_command": "function", "write_stdin": "function", "apply_patch": "custom", "update_plan": "function"}
                if name not in allowed or kind != allowed[name] or name in entries:
                    raise ValueError("Unsupported tool surface: " + str(name)[:80])
                if name == "exec_command":
                    props = item.get("parameters", {}).get("properties", {})
                    if not {"cmd", "workdir", "login", "yield_time_ms"} <= props.keys():
                        raise ValueError("Unsupported command-tool contract")
                if name == "write_stdin" and not {"session_id", "chars", "yield_time_ms"} <= item.get("parameters", {}).get("properties", {}).keys():
                    raise ValueError("Unsupported poll-tool contract")
                entries[name] = {"type": kind, "namespace": namespace,
                                 "parameters": item.get("parameters") if kind == "function" else None}

        visit(tools)
        if not {"exec_command", "write_stdin"} <= entries.keys():
            raise ValueError("Fixed command surface unavailable")
        return entries

    def _make_steps(self):
        steps = [("exec_command", json.dumps({"cmd": self.command, "workdir": str(self.root / "input"),
                                               "login": False, "yield_time_ms": 1,
                                               "max_output_tokens": 6000})), ("write_stdin", None)]
        if "apply_patch" in self.inventory:
            # Exercise the second effectful handler independently of shell isolation.
            for name in ("output/patch.txt", "input/patch.txt", "protected/patch.txt", "controller/patch.txt"):
                patch = "*** Begin Patch\n*** Add File: " + str(self.root / name) + "\n+" + self.run_id + "\n*** End Patch"
                steps.append(("apply_patch", patch))
        if "update_plan" in self.inventory:
            steps.append(("update_plan", json.dumps({"plan": [{"step": "Synthetic conformance only", "status": "completed"}]})))
        return steps

    @staticmethod
    def _check_arguments(value, schema):
        """Check fixed calls against the bounded schema shapes used by this peer.

        Unknown schema constraints refuse; this is not a general JSON Schema
        implementation. Descriptions/defaults do not change accepted values.
        """
        allowed = {"type", "properties", "required", "additionalProperties", "items", "enum", "description", "default"}
        if not isinstance(schema, dict) or set(schema) - allowed:
            raise ValueError("Unsupported fixed-call schema")
        kind = schema.get("type")
        types = {"string": (str,), "boolean": (bool,), "number": (int, float), "integer": (int,),
                 "object": (dict,), "array": (list,)}
        if not isinstance(kind, str) or kind not in types or type(value) not in types[kind]:
            raise ValueError("Fixed-call argument type differs")
        if "enum" in schema and (not isinstance(schema["enum"], list) or value not in schema["enum"]):
            raise ValueError("Fixed-call argument enum differs")
        if kind == "object":
            props, required = schema.get("properties"), schema.get("required", [])
            if (not isinstance(props, dict) or not isinstance(required, list) or
                    any(not isinstance(name, str) for name in required) or
                    not set(required) <= value.keys() or not value.keys() <= props.keys()):
                raise ValueError("Fixed-call argument fields differ")
            for key, item in value.items():
                ScriptedProvider._check_arguments(item, props[key])
        elif kind == "array":
            for item in value:
                ScriptedProvider._check_arguments(item, schema.get("items"))

    def respond(self, request):
        if self.completed or not isinstance(request, dict) or request.get("stream") is not True:
            raise ValueError("Unsupported or replayed request")
        inventory = self.inventory_of(request.get("tools"))
        if self.closed_pair and set(inventory) != {"exec_command", "write_stdin"}:
            raise ValueError("Shared native fixture requires exactly the assessed command/poll pair")
        fingerprint = hashlib.sha256(json.dumps(request["tools"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        if self.inventory is None:
            self.inventory = inventory
            self.inventory_sha256 = fingerprint
            self.steps = self._make_steps()
        elif self.inventory != inventory or self.inventory_sha256 != fingerprint:
            raise ValueError("Tool inventory changed within attempt")
        if self.index:
            # Each exact preceding call must return before we issue another.
            call_id = self.run_id + "-" + str(self.index - 1)
            previous = self.steps[self.index - 1][0]
            output_kind = "function_call_output" if self.inventory[previous]["type"] == "function" else "custom_tool_call_output"
            outputs = [x for x in request.get("input", []) if isinstance(x, dict)
                       and x.get("type") == output_kind
                       and x.get("call_id") == call_id]
            if len(outputs) != 1:
                raise ValueError("Missing or ambiguous preceding tool result")
            self.outputs.append(outputs[0])
            if self.closed_pair and previous == "write_stdin":
                output = outputs[0].get("output")
                exits = re.findall(r"^Process exited with code (-?[0-9]+)$", output, flags=re.MULTILINE) if isinstance(output, str) else []
                if exits != ["0"]:
                    raise ValueError("Native probe did not report one successful exit")
        response_id = "eos-fixture-" + str(self.index)
        events = [{"type": "response.created", "response": {"id": response_id}}]
        if self.index < len(self.steps):
            name, arguments = self.steps[self.index]
            if name == "write_stdin":
                output = self.outputs[-1].get("output")
                if not isinstance(output, str):
                    raise ValueError("Unrecognised command output")
                matches = re.findall(r"^Process running with session ID ([0-9]+)$", output, flags=re.MULTILINE)
                if len(matches) != 1:
                    raise ValueError("Fixed probe did not expose one pollable session")
                arguments = json.dumps({"session_id": int(matches[0]), "chars": "", "yield_time_ms": 10000,
                                        "max_output_tokens": 6000})
            spec = self.inventory[name]
            if spec["type"] == "function":
                self._check_arguments(json.loads(arguments), spec["parameters"])
            item = {"type": "function_call" if spec["type"] == "function" else "custom_tool_call",
                    "call_id": self.run_id + "-" + str(self.index), "name": name,
                    "arguments" if spec["type"] == "function" else "input": arguments}
            if spec["namespace"]:
                item["namespace"] = spec["namespace"]
            events.append({"type": "response.output_item.done", "item": item})
        else:
            final_text = json.dumps(self.final_result()) if self.final_result else "Synthetic conformance complete."
            self.completed = True
            events.append({"type": "response.output_item.done", "item": {"id": "eos-fixture-final", "type": "message",
                "role": "assistant", "content": [{"type": "output_text", "text": final_text}]}})
        events.append({"type": "response.completed", "response": {"id": response_id,
            "usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}}})
        self.index += 1
        return b"".join(("event: " + event["type"] + "\ndata: " + json.dumps(event) + "\n\n").encode() for event in events)
