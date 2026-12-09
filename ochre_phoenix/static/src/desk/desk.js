import { Component, onWillStart, proxy, useProps } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

export class PhoenixDesk extends Component {
    static template = "ochre_phoenix.Desk";
    props = useProps(standardActionServiceProps);

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = proxy({ data: null, loading: true });
        onWillStart(() => this.load());
    }

    async load() {
        this.state.loading = true;
        this.state.data = await this.orm.call("ochre.phoenix.desk", "get_data", []);
        this.state.loading = false;
    }

    open(model, domain, name) {
        const views = model === "crm.lead"
            ? [[false, "list"], [false, "kanban"], [false, "form"]]
            : [[false, "list"], [false, "form"]];
        this.action.doAction({
            type: "ir.actions.act_window",
            name: name,
            res_model: model,
            domain: domain,
            views: views,
            context: { active_test: model !== "crm.lead" },
        });
    }

    openTile(tile) {
        this.open(tile.model, tile.domain, tile.name);
    }

    openRecord(id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "crm.lead",
            res_id: id,
            views: [[false, "form"]],
        });
    }
}

registry.category("actions").add("ochre_phoenix.desk", PhoenixDesk);
