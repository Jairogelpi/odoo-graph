/** @odoo-module **/

import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class OdoographExplorer extends Component {
    static template = "odoograph_explorer.Main";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = proxy({
            tab: "Overview", overview: {}, activity: { items: [] }, catalog: { agents: [] },
            graph: { nodes: [], edges: [] }, graphQuery: "", graphSelected: null,
            execution: null, selected: null, loading: false, error: null,
            activityOffset: 0, activityHasMore: false,
        });
        onWillStart(() => this.load());
    }

    async load() {
        this.state.loading = true;
        this.state.error = null;
        try {
            const [overview, activity, catalog, graph] = await Promise.all([
                this.orm.call("odoograph.explorer", "overview", []),
                this.orm.call("odoograph.explorer", "activity", [0, 25]),
                this.orm.call("odoograph.explorer", "catalog", []),
                this.orm.call("odoograph.explorer", "structure_graph", ["", "", 0, 25]),
            ]);
            this.state.overview = overview;
            this.state.activity = activity;
            this.state.activityHasMore = activity.has_more;
            this.state.catalog = catalog;
            this.state.graph = graph;
        } catch (error) {
            this.state.error = error.message || "Explorer data is unavailable for this account.";
        } finally {
            this.state.loading = false;
        }
    }

    async showTab(tab) {
        this.state.tab = tab;
        if (tab === "Live") await this.loadActivity(0);
        if (tab === "Graph") await this.loadGraph("", "", 0);
    }

    async loadActivity(offset) {
        this.state.loading = true;
        try {
            const page = await this.orm.call("odoograph.explorer", "activity", [offset, 25]);
            this.state.activity = offset ? { ...page, items: [...this.state.activity.items, ...page.items] } : page;
            this.state.activityOffset = offset;
            this.state.activityHasMore = page.has_more;
        } catch (error) {
            this.state.error = error.message || "Could not load activity.";
        } finally {
            this.state.loading = false;
        }
    }

    async nextActivity() {
        if (this.state.activity.next_offset !== null && this.state.activity.next_offset !== undefined) {
            await this.loadActivity(this.state.activity.next_offset);
        }
    }

    async openExecution(id) {
        this.state.selected = id;
        this.state.tab = "Evidence";
        this.state.resolved = null;
        this.state.loading = true;
        try {
            this.state.execution = await this.orm.call("odoograph.explorer", "execution", [id]);
        } catch (error) {
            this.state.error = error.message || "This execution is unavailable under your current access.";
            this.state.execution = null;
        } finally {
            this.state.loading = false;
        }
    }

    async resolve(reference) {
        try {
            const evidence = await this.orm.call("odoograph.explorer", "resolve", [reference]);
            this.state.resolved = evidence || { reference, attribution: "Unavailable or no longer authorized." };
        } catch (error) {
            this.state.resolved = { reference, attribution: "Unavailable or no longer authorized." };
        }
    }

    formattedResolvedEvidence() {
        return JSON.stringify(this.state.resolved, null, 2);
    }

    async openNode(node) {
        await this.action.doAction({
            type: "ir.actions.act_window",
            res_model: node.model,
            res_id: node.id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    async openCatalogReference(reference) {
        const [model, id] = reference.split(":");
        if (model && id) await this.openNode({ model, id: Number(id) });
    }

    async loadGraph(query = this.state.graphQuery, nodeId = "", offset = 0) {
        this.state.loading = true;
        this.state.error = null;
        this.state.graphQuery = query;
        try {
            const page = await this.orm.call("odoograph.explorer", "structure_graph", [query, nodeId, offset, 25]);
            if (offset) {
                const unique = (rows, key) => [...new Map([...rows, ...page[key]].map((row) => [
                    key === "edges" ? `${row.from}|${row.relation}|${row.to}` : row.id, row,
                ])).values()];
                this.state.graph = {
                    ...page,
                    nodes: unique(this.state.graph.nodes, "nodes"),
                    edges: unique(this.state.graph.edges, "edges"),
                };
            } else {
                this.state.graph = page;
            }
            this.state.graphSelected = nodeId || null;
        } catch (error) {
            this.state.error = error.message || "The structural graph is unavailable.";
        } finally {
            this.state.loading = false;
        }
    }

    async selectGraphNode(node) {
        await this.loadGraph(this.state.graphQuery, node.id, 0);
    }

    async nextGraphPage() {
        const next = this.state.graph.next_offset;
        if (next !== null && next !== undefined) {
            await this.loadGraph(this.state.graphQuery, this.state.graphSelected || "", next);
        }
    }

    async pageExecution(kind) {
        const key = kind === "effects" ? "next_effect_offset" : "next_operation_offset";
        const next = this.state.execution?.[key];
        if (next === null || next === undefined) return;
        this.state.loading = true;
        try {
            const page = await this.orm.call("odoograph.explorer", "execution", [
                this.state.selected,
                kind === "operations" ? next : 0,
                kind === "effects" ? next : 0,
                25,
            ]);
            const listKey = kind === "effects" ? "effects" : "operations";
            this.state.execution = {
                ...page,
                [listKey]: [...this.state.execution[listKey], ...page[listKey]],
                sources: this.state.execution.sources,
            };
        } catch (error) {
            this.state.error = error.message || "Could not load the next page.";
        } finally {
            this.state.loading = false;
        }
    }
}

registry.category("actions").add("odoograph_explorer.main", OdoographExplorer);
