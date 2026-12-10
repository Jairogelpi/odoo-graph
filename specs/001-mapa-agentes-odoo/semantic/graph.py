"""Build and query the INV-00.03 research graph using local evidence files."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parent
INVENTORY = ROOT.parent / "inventory"
OUTPUT = ROOT / "graph.json"
CONFIG = "configuration.json"
RUNTIME = "../inventory/registry-contracts.json.gz"
CATALOG = "../inventory/addons.jsonl"
TRACE = "../dynamic/native-turn.json"
BROWSER = "../inventory/browser-registry.json"
OUTPUT_CONTRACTS = "../inventory/tool-outputs.json"
ACCESS_EVIDENCE = "permission-validation.json"
FOCUS_MODELS = {
    "ai.agent", "ai.skill", "ai.agent.source", "ai.embedding", "ai.session", "ai.session.event",
    "ai.composer", "ai.prompt.button", "ai.automation.trigger", "base.automation", "ir.cron",
    "ir.actions.server", "ir.access", "ir.attachment", "res.partner.category", "res.currency",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


class Graph:
    def __init__(self, build, database):
        self.build = build
        self.database = database
        self.nodes = {}
        self.edges = []

    def node(self, identity, kind, label, provenance, origin, **attrs):
        fact = {"kind": provenance, "at": origin}
        if identity in self.nodes:
            current = self.nodes[identity]
            assert current["type"] == kind, identity
            if fact not in current["evidence"]:
                current["evidence"].append(fact)
            current.update(attrs)
        else:
            self.nodes[identity] = {"id": identity, "type": kind, "label": label,
                                    "version": self.build, "evidence": [fact], **attrs}
        return identity

    def edge(self, source, relation, target, provenance, origin, **attrs):
        assert source in self.nodes and target in self.nodes, (source, relation, target)
        self.edges.append({"from": source, "relation": relation, "to": target,
                           "version": self.build, "evidence": {"kind": provenance, "at": origin}, **attrs})

    def model(self, name, provenance, origin):
        return self.node(f"model:{name}", "model", name, provenance, origin)

    def data(self):
        return {"odoo_version": self.build, "database": self.database,
                "nodes": list(self.nodes.values()), "edges": self.edges}


def inventory_edges(graph, runtime):
    with (INVENTORY / "addons.jsonl").open(encoding="utf-8") as file:
        rows = list(map(json.loads, file))
    for row in rows:
        name = row["addon"]
        graph.node(f"addon:{name}", "addon", name, "declared", f"{CATALOG}#{name}",
                   state=(row["db"] or {}).get("state", "not_registered"),
                   path=row["odoo_resolved_path"])
    for row in rows:
        name = row["addon"]
        for dependency in row.get("manifest", {}).get("depends", []):
            graph.edge(f"addon:{name}", "depends_on", f"addon:{dependency}", "declared", f"{CATALOG}#{name}.manifest.depends")

    for name in sorted(FOCUS_MODELS & runtime["models"].keys()):
        origin = f"{RUNTIME}#{name}"
        owner = graph.model(name, "registered", origin)
        contract = runtime["models"][name]
        for addon in contract["addons_in_mro"]:
            if f"addon:{addon}" in graph.nodes:
                graph.edge(f"addon:{addon}", "contributes_to_registered_model", owner, "registered", origin)
        for field, info in contract["relations"].items():
            path = f"{origin}.relations.{field}"
            if target := info.get("comodel_name"):
                graph.edge(owner, "field_relates_to",
                           graph.model(target, "registered", path), "registered", path, field=field, field_type=info["type"])
            elif info["type"] in {"reference", "many2one_reference"}:
                dynamic = graph.node(f"target:{name}.{field}", "dynamic_target", f"{name}.{field}", "registered", path)
                graph.edge(owner, "field_target_is_dynamic", dynamic, "registered", path, field=field)

    for route in runtime["routes"]:
        path = route["path"]
        if not path.startswith("/ai/") and path != "/mcp":
            continue
        origin = f"{RUNTIME}#{route['endpoint']}"
        route_id = graph.node(f"route:{path}:{route['endpoint']}", "route", path, "registered", origin,
                              contract={key: value for key, value in route.items() if key != "path"})
        related = {
            "/ai/start_session_advance": "ai.session", "/ai/resume_pending_interaction": "ai.session",
            "/ai/completion_result_ready": "ai.session", "/mcp": "ir.actions.server",
        }
        if path in related:
            graph.edge(route_id, "participates_in", f"model:{related[path]}", "declared",
                       "../research.md#mapa-de-puntos-de-integración")


def configuration_edges(graph, data):
    ids = {}
    types = {
        "agents": ("agent", "ai.agent"), "skills": ("skill", "ai.skill"),
        "tools": ("tool", "ir.actions.server"), "composers": ("trigger", "ai.composer"),
        "automations": ("trigger", "base.automation"), "sources": ("source", "ai.agent.source"),
        "prompts": ("prompt", "ai.prompt.button"), "actions": ("action", "ir.actions.server"),
    }
    for group, (kind, model) in types.items():
        ids[group] = {}
        for row in data[group]:
            key = row["xmlid"] or f"{data['db']}:{model}:{row['id']}"
            identity = f"{kind}:{key}"
            origin = f"{CONFIG}#{group}/{row['id']}"
            label = row.get("ai_tool_name") or row.get("name") or row.get("interface_key") or key
            attrs = {attr: row[attr] for attr in ("active", "type", "status", "is_active", "use_in_ai", "use_in_mcp", "is_readonly") if attr in row}
            if group == "tools":
                attrs["input_schema"] = data["tool_schemas"][str(row["id"])]
            ids[group][row["id"]] = graph.node(identity, kind, label, "configured", origin, **attrs)
            graph.edge(identity, "instance_of", graph.model(model, "configured", origin), "configured", origin)

    relations = [
        ("agents", "skill_ids", "declares_skill", "skills", False),
        ("agents", "allowed_agent_ids", "may_delegate_to", "agents", False),
        ("skills", "tool_ids", "declares_tool", "tools", False),
        ("composers", "ai_agent_id", "selects_agent", "agents", True),
        ("automations", "ai_agent_id", "configures_agent_trigger", "agents", True),
        ("automations", "action_server_ids", "configures_action", "actions", False),
        ("sources", "agent_id", "source_for_agent", "agents", True),
        ("sources", "parent_id", "child_source_of", "sources", True),
        ("prompts", "composer_id", "offered_by", "composers", True),
    ]
    for group, field, relation, target_group, single in relations:
        for row in data[group]:
            targets = [row[field]] if single and row.get(field) else row.get(field) or []
            for target in targets:
                graph.edge(ids[group][row["id"]], relation, ids[target_group][target], "configured",
                           f"{CONFIG}#{group}/{row['id']}.{field}")
    for agent_id, tools in data["default_tools"].items():
        for tool in tools:
            graph.edge(ids["agents"][int(agent_id)], "has_default_tool", ids["tools"][tool],
                       "registered", f"{CONFIG}#default_tools/{agent_id}")
    for group, field, relation in (("tools", "model_id", "technical_action_model"),
                                   ("actions", "model_id", "technical_action_model"),
                                   ("composers", "focused_model_id", "focuses_model"),
                                   ("automations", "model_id", "trigger_model")):
        for row in data[group]:
            if model := row.get(field):
                origin = f"{CONFIG}#{group}/{row['id']}.{field}"
                graph.edge(ids[group][row["id"]], relation, graph.model(model, "configured", origin), "configured", origin)
    mcp = [node for node in graph.nodes.values() if node["type"] == "route" and node["label"] == "/mcp"]
    for row in data["tools"]:
        if row.get("use_in_mcp"):
            for route in mcp:
                graph.edge(route["id"], "declares_mcp_tool", ids["tools"][row["id"]], "configured", f"{CONFIG}#tools/{row['id']}.use_in_mcp")

    for model, rules in data["model_access"].items():
        for rule in rules:
            origin = f"{CONFIG}#model_access/{model}/{rule['id']}"
            acl = graph.node(f"acl:{data['db']}:{rule['id']}", "access_rule", str(rule["id"]), "configured", origin,
                             operations=rule["operation"], has_domain=rule["has_domain"])
            graph.edge(acl, "applies_to_model", graph.model(model, "configured", origin), "configured", origin)
            if rule["group"]:
                role = graph.node(f"group:{rule['group']}", "group", rule["group"], "configured", origin)
                graph.edge(acl, "scoped_to_group", role, "configured", origin)
    return {row["ai_tool_name"]: ids["tools"][row["id"]] for row in data["tools"] if row["ai_tool_name"]}


def observation_edges(graph, tools):
    trace = read(ROOT.parent / "dynamic" / "native-turn.json")
    linked_tools = set()
    for case in trace["cases"]:
        tag = case["case"]
        origin = f"{TRACE}#cases/{tag}"
        session = graph.node(f"trace:{tag}", "execution", tag, "observed", origin,
                             database=trace["database"], states=case["states"], simulated_model=True)
        source = graph.node(f"trace-source:{tag}", "source", "Adjunto sintético", "observed", origin + ".source")
        graph.edge(session, "retrieved_source", source, "observed", origin + ".source")
        actor = graph.node(f"trace-actor:{tag}", "execution_identity", "Solicitante interno del ensayo", "observed",
                           origin + ".callback_context", **case["callback_context"])
        graph.edge(session, "resumed_as", actor, "observed", origin + ".callback_context")
        tool_name = case["dispatch"][0]["tool"]
        declaration = graph.node(f"tool-symbol:{tool_name}", "tool_symbol", tool_name, "observed", origin + ".dispatch")
        if tool_name in tools and tool_name not in linked_tools:
            graph.edge(tools[tool_name], "declares_tool_symbol", declaration, "configured", CONFIG)
            linked_tools.add(tool_name)
        call = graph.node(f"tool-call:{tag}:1", "tool_call", tool_name, "observed", origin + ".dispatch",
                          success=case["tool_result"]["success"], confirmation=case["confirmation"])
        graph.edge(session, "executed_tool_call", call, "observed", origin + ".events")
        graph.edge(call, "invoked_symbol", declaration, "observed", origin + ".dispatch")
        effect = graph.node(f"effect:{tag}", "business_effect", case["related_model"], "observed", origin,
                            before=case["before"], after=case["database_value_after"], writes=len(case["business_writes"]))
        graph.edge(call, "produced_effect" if case["business_writes"] else "was_denied", effect, "observed", origin)
        graph.edge(effect, "concerns_model", graph.model(case["related_model"], "observed", origin), "observed", origin)

    origin = "../quickstart.md#7-verificar-oauth-mediante-descubrimiento"
    session = graph.node("trace:mcp-oauth-read", "execution", "Lectura MCP con OAuth", "observed", origin,
                         database=graph.database, native_chat_session=False)
    actor = graph.node("trace-actor:mcp-oauth-read", "execution_identity", "Usuario interno titular del token",
                       "observed", origin, scope="mcp")
    graph.edge(session, "authenticated_as", actor, "observed", origin)
    call = graph.node("tool-call:mcp-oauth-read", "tool_call", "ai_tool_get_fields", "observed", origin, success=True)
    graph.edge(session, "executed_tool_call", call, "observed", origin)
    if "ai_tool_get_fields" in tools:
        graph.edge(call, "invoked_configured_tool", tools["ai_tool_get_fields"], "observed", origin)
    graph.edge(call, "read_model_metadata", graph.model("res.currency", "observed", origin), "observed", origin, fields_returned=17)


def closure_edges(graph, tools):
    browser = read(ROOT / BROWSER)
    for context, page in browser["contexts"].items():
        origin = f"{BROWSER}#contexts/{context}"
        client = graph.node(f"client:{context}", "web_context", context, "observed", origin)
        services = {}
        dependencies = []
        for category, entries in page["categories"].items():
            for entry in entries:
                key = entry["key"]
                entry_origin = f"{origin}/{category}/{key}"
                member = graph.node(f"client-extension:{context}:{category}:{key}", "web_extension", key,
                                    "observed", entry_origin, category=category)
                graph.edge(client, "registered_client_extension", member, "observed", entry_origin)
                if category == "services":
                    services[key] = member
                    dependencies.extend((member, name, entry_origin) for name in entry["dependencies"])
        for member, name, entry_origin in dependencies:
            target = services.get(name)
            if target is None:
                target = graph.node(f"client-declared-service:{context}:{name}", "service_dependency",
                                    name, "declared", entry_origin)
            graph.edge(member, "client_service_depends_on", target, "observed", entry_origin)

    for tool in read(ROOT / OUTPUT_CONTRACTS)["tools"]:
        origin = f"{OUTPUT_CONTRACTS}#tools/{tool['id']}"
        contract = graph.node(f"tool-output:{tool['id']}", "output_contract", tool["name"] or str(tool["id"]),
                              "declared", origin, status=tool["status"], producers=tool.get("producers", []),
                              action_result=tool.get("action_result", []))
        if tool["name"] in tools:
            graph.edge(tools[tool["name"]], "has_output_contract", contract, "declared", origin)

    evidence = read(ROOT / ACCESS_EVIDENCE)
    for situation in ("before_revocation", "after_revocation"):
        origin = f"{ACCESS_EVIDENCE}#{situation}"
        check = graph.node(f"permission-check:{situation}", "effective_permission", situation, "observed", origin,
                           operation=evidence["operation"], **evidence[situation])
        graph.edge(check, "checked_record_of_model", graph.model(evidence["model"], "observed", origin), "observed", origin)


def build():
    config = read(ROOT / CONFIG)
    snapshot = read(INVENTORY / "snapshot.json")
    assert (config["db"], config["odoo_version"]) == (snapshot["db"], snapshot["odoo_version"])
    with gzip.open(INVENTORY / "registry-contracts.json.gz", "rt", encoding="utf-8") as file:
        runtime = json.load(file)
    graph = Graph(config["odoo_version"], config["db"])
    inventory_edges(graph, runtime)
    tools = configuration_edges(graph, config)
    observation_edges(graph, tools)
    closure_edges(graph, tools)
    OUTPUT.write_text(json.dumps(graph.data(), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return graph.data()


def matched(nodes, selector, kind=None):
    matches = [
        node for identity, node in nodes.items()
        if (kind is None or node["type"] == kind)
        and selector in {identity, identity.split(":", 1)[-1], node["label"]}
    ]
    if len(matches) != 1:
        raise SystemExit(f"Select a unique node ID. Matches: {[node['id'] for node in matches]}")
    return matches[0]


def agent_query(nodes, edges, focus):
    root = focus["id"]
    skills = [edge for edge in edges if edge["from"] == root and edge["relation"] == "declares_skill"]
    skill_ids = {edge["to"] for edge in skills}
    tools = [edge for edge in edges if
             (edge["from"] in skill_ids and edge["relation"] == "declares_tool")
             or (edge["from"] == root and edge["relation"] == "has_default_tool")]
    tool_ids = {edge["to"] for edge in tools}
    return {
        "agent": focus,
        "triggers": [edge | {"trigger": nodes[edge["from"]]} for edge in edges if edge["to"] == root
                     and edge["relation"] in {"selects_agent", "configures_agent_trigger"}],
        "skills": [edge | {"label": nodes[edge["to"]]["label"]} for edge in skills],
        "tools": [edge | {"label": nodes[edge["to"]]["label"]} for edge in tools],
        "technical_action_models": [edge for edge in edges if edge["from"] in tool_ids
                                    and edge["relation"] == "technical_action_model"],
        "execution_identity": {"status": "depends_on_invocation", "evidence": "../dynamic/native-turn.json"},
        "business_model_write_access": {"evaluation": "permissions", "evidence": ACCESS_EVIDENCE},
    }


def query(data, command, selector):
    nodes = {node["id"]: node for node in data["nodes"]}
    edges = data["edges"]
    if command in {"build", "summary"}:
        return {"nodes": dict(Counter(node["type"] for node in nodes.values())),
                "edges": dict(Counter(edge["relation"] for edge in edges))}
    focus = matched(nodes, selector, {"agent": "agent", "trace": "execution"}.get(command))
    if command == "agent":
        return agent_query(nodes, edges, focus)
    selected = {focus["id"]}
    if command == "trace":
        relations = {"executed_tool_call", "retrieved_source", "resumed_as", "authenticated_as",
                     "invoked_symbol", "invoked_configured_tool", "produced_effect", "was_denied",
                     "concerns_model", "read_model_metadata"}
        for _ in range(3):
            selected |= {edge["to"] for edge in edges if edge["from"] in selected and edge["relation"] in relations}
        adjacent = [edge for edge in edges if edge["from"] in selected and edge["relation"] in relations]
    else:
        adjacent = [edge for edge in edges if edge["from"] in selected or edge["to"] in selected]
        selected |= {edge[endpoint] for edge in adjacent for endpoint in ("from", "to")}
    return {"node": focus, "related_nodes": [nodes[key] for key in sorted(selected - {focus["id"]})],
            "relations": adjacent}


def native_permissions(request):
    source = "INV00_PERMISSION_INPUT = " + repr(request) + "\n"
    source += (ROOT / "check_permissions.py").read_text(encoding="utf-8")
    result = subprocess.run(
        ["docker", "exec", "-i", "odoo20_app", "python3", "/opt/odoo/setup/odoo", "shell",
         "-c", "/etc/odoo/odoo.conf", "-d", "inv00_lab", "--no-http", "--log-level=error"],
        input=source, encoding="utf-8", capture_output=True, timeout=60, check=True,
    )
    prefix = "INV00_PERMISSION_JSON="
    return json.loads(next(line[len(prefix):] for line in result.stdout.splitlines() if line.startswith(prefix)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "summary", "agent", "trace", "neighbors", "permissions", "validate-access"])
    parser.add_argument("selector", nargs="?")
    parser.add_argument("--user-id", type=int)
    parser.add_argument("--model")
    parser.add_argument("--record-id", type=int)
    parser.add_argument("--company-id", type=int)
    parser.add_argument("--operation", choices=["read", "write", "unlink"], default="write")
    args = parser.parse_args()
    if args.command == "permissions":
        if not (args.model and all(value and value > 0 for value in (args.user_id, args.record_id, args.company_id))):
            parser.error("permissions requires --user-id, --model, --record-id and --company-id")
        result = native_permissions({name: getattr(args, name) for name in ("user_id", "model", "record_id", "company_id", "operation")})
    elif args.command == "validate-access":
        result = native_permissions(None)
        (ROOT / ACCESS_EVIDENCE).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    elif args.command not in {"build", "summary"} and not args.selector:
        parser.error("this query requires a node ID or label")
    else:
        result = query(build() if args.command == "build" else read(OUTPUT), args.command, args.selector)
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
