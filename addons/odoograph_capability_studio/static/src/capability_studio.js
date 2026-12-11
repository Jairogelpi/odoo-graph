/** @odoo-module **/

import { Component, onWillStart, proxy, useProps } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class CapabilityStudio extends Component {
    static template = "odoograph_capability_studio.Main";
    props = useProps();

    setup() {
        this.orm = useService("orm");
        this.state = proxy({
            loading: false,
            error: null,
            notice: null,
                context: { can_publish: false, company: "", business_date: "" },
            capabilities: [],
            selectedCapability: null,
            versionId: null,
            revision: null,
            versionState: "draft",
            digest: "",
            intent: "Quiero automatizar la gestión de cobros pendientes sin perder el control de las comunicaciones con los clientes.",
            contractText: "",
            validation: null,
            proposalGraph: null,
            preview: null,
            selectedEffectIds: [],
            history: [],
        });
        onWillStart(() => this.load());
    }

    async load() {
        this.state.loading = true;
        this.state.error = null;
        try {
            const [context, capabilities] = await Promise.all([
                this.orm.call("odoograph.capability", "studio_context", []),
                this.orm.call("odoograph.capability", "list_capabilities", []),
            ]);
            this.state.context = context;
            this.state.capabilities = capabilities;
            if (capabilities.length) await this.selectCapability(capabilities[0].id);
        } catch (error) {
            this.state.error = error.message || "Capability Studio is unavailable for this account.";
        } finally {
            this.state.loading = false;
        }
    }

    async selectCapability(id) {
        const capability = this.state.capabilities.find((item) => item.id === id);
        if (!capability) return;
        this.state.selectedCapability = capability;
        this.state.preview = null;
        this.state.history = await this.orm.call("odoograph.capability", "run_history", [id]);
        if (capability.version_id) await this.loadVersion(capability.version_id);
    }

    async loadVersion(id) {
        const version = await this.orm.call("odoograph.capability", "get_version", [id]);
        this.state.versionId = version.id;
        this.state.revision = version.revision;
        this.state.versionState = version.state;
        this.state.digest = version.digest;
        this.state.contractText = JSON.stringify(version.contract, null, 2);
        this.state.validation = version.validation;
        this.state.selectedCapability = this.state.capabilities.find((item) => item.id === version.capability_id) || this.state.selectedCapability;
    }

    async propose() {
        this.state.loading = true;
        this.state.error = null;
        this.state.notice = null;
        try {
            const proposal = await this.orm.call("odoograph.capability", "create_from_intent", [this.state.intent]);
            this.state.proposalGraph = proposal.graph;
            this.state.selectedCapability = { id: proposal.capability_id, name: proposal.name };
            this.state.capabilities = await this.orm.call("odoograph.capability", "list_capabilities", []);
            await this.loadVersion(proposal.version_id);
            this.state.notice = "Se creó un borrador con la receta determinista del laboratorio; no se llamó a ningún proveedor de IA.";
        } catch (error) {
            this.state.error = error.message || "No se pudo proponer la capacidad.";
        } finally {
            this.state.loading = false;
        }
    }

    async saveDraft() {
        this.state.error = null;
        this.state.notice = null;
        try {
            const contract = JSON.parse(this.state.contractText);
            const result = await this.orm.call("odoograph.capability", "save_draft", [this.state.versionId, contract]);
            this.state.digest = result.digest || "";
            this.state.validation = null;
            this.state.versionState = "draft";
            this.state.notice = "Borrador guardado; la aprobación anterior ya no es válida.";
        } catch (error) {
            this.state.error = error.message || "El contrato no es JSON válido.";
        }
    }

    async validate() {
        this.state.loading = true;
        this.state.error = null;
        this.state.notice = null;
        try {
            const contract = JSON.parse(this.state.contractText);
            await this.orm.call("odoograph.capability", "save_draft", [this.state.versionId, contract]);
            const result = await this.orm.call("odoograph.capability", "validate_draft", [this.state.versionId]);
            this.state.validation = result;
            this.state.digest = result.digest;
            this.state.versionState = result.valid ? "validated" : "draft";
            this.state.notice = result.valid ? "Contrato validado de forma determinista; aún no está publicado." : null;
        } catch (error) {
            this.state.error = error.message || "No se pudo validar el contrato.";
        } finally {
            this.state.loading = false;
        }
    }

    async approve() {
        this.state.error = null;
        try {
            const result = await this.orm.call("odoograph.capability", "approve_version", [this.state.versionId]);
            this.state.versionState = result.state;
            this.state.notice = "Aprobación ligada a la versión y al digest mostrado.";
        } catch (error) {
            this.state.error = error.message || "No se pudo aprobar la versión.";
        }
    }

    async publish() {
        this.state.error = null;
        try {
            const result = await this.orm.call("odoograph.capability", "publish_version", [this.state.versionId]);
            this.state.versionState = result.state;
            this.state.notice = `Versión ${result.revision} publicada y disponible para futuras ejecuciones.`;
            this.state.capabilities = await this.orm.call("odoograph.capability", "list_capabilities", []);
        } catch (error) {
            this.state.error = error.message || "No se pudo publicar la capacidad.";
        }
    }

    async newRevision() {
        this.state.error = null;
        try {
            const result = await this.orm.call("odoograph.capability", "create_draft_revision", [this.state.selectedCapability.id]);
            await this.loadVersion(result.id);
            this.state.versionState = result.state;
            this.state.validation = null;
            this.state.notice = `Nuevo borrador de la versión ${result.revision}; la publicada sigue intacta.`;
        } catch (error) {
            this.state.error = error.message || "No se pudo crear una nueva revisión.";
        }
    }

    async previewRun() {
        this.state.loading = true;
        this.state.error = null;
        try {
            const date = this.state.context.business_date;
            this.state.preview = await this.orm.call("odoograph.capability", "preview_collections", [this.state.versionId, date]);
            this.state.selectedEffectIds = [];
            this.state.notice = "Vista previa solamente. No se han creado actividades ni enviado comunicaciones.";
        } catch (error) {
            this.state.error = error.message || "No se pudo preparar la vista previa.";
        } finally {
            this.state.loading = false;
        }
    }

    toggleEffect(id, checked) {
        const chosen = new Set(this.state.selectedEffectIds);
        if (checked) chosen.add(id); else chosen.delete(id);
        this.state.selectedEffectIds = [...chosen];
    }

    async confirmEffects() {
        if (!this.state.preview) return;
        this.state.loading = true;
        this.state.error = null;
        try {
            this.state.preview = await this.orm.call("odoograph.capability", "confirm_run", [
                this.state.preview.id,
                this.state.selectedEffectIds,
            ]);
            this.state.notice = `Resultado: ${this.state.preview.state}; verificación: ${this.state.preview.verification_state}.`;
            this.state.history = await this.orm.call("odoograph.capability", "run_history", [this.state.preview.capability_id]);
        } catch (error) {
            this.state.error = error.message || "No se pudieron crear las actividades seleccionadas.";
        } finally {
            this.state.loading = false;
        }
    }

    async cancelPreview() {
        if (!this.state.preview) return;
        try {
            this.state.preview = await this.orm.call("odoograph.capability", "cancel_run", [this.state.preview.id]);
            this.state.notice = "Vista previa cancelada; no se escribió ningún registro.";
        } catch (error) {
            this.state.error = error.message || "No se pudo cancelar la vista previa.";
        }
    }
}

registry.category("actions").add("odoograph_capability_studio.main", CapabilityStudio);
