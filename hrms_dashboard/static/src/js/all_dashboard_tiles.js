/** @odoo-module */
import { registry} from '@web/core/registry';
import { useService } from "@web/core/utils/hooks";
const { Component, onWillStart, onMounted} = owl
import { jsonrpc } from "@web/core/network/rpc_service";
import { _t } from "@web/core/l10n/translation";
import { session } from "@web/session";
import { WebClient } from "@web/webclient/webclient";
export class AllDashboardTiles extends Component {
    setup() {
        this.action = useService('action')
        this.orm = useService('orm')
        this.actionService = useService("action");
    }
    get_pos_dashboard(){
        this.actionService.doAction({
                id: "dashboard_pos.pos_order_action",
                type: "ir.actions.client",
                tag: "pos_order_menu",
                name: _t("POS Dashboard"),
            },
            { clearBreadcrumbs: true }
        );
    }

    get_sales_dashboard(){
        this.actionService.doAction({
                id: 293,
                type: "ir.actions.client",
                tag: "action_spreadsheet_dashboard",
                name: _t("Sales Dashboard"),
            },
            { clearBreadcrumbs: true }
        );
    }
    get_crm_dashboard(){
        this.actionService.doAction({
                id: "crm_dashboard.action_crm_lead_all_dashboard",
                type: "ir.actions.client",
                tag: "crm_dashboard",
                name: _t("CRM Dashboard"),
            },
            { clearBreadcrumbs: true }
        );
    }

    get_inventory_dashboard(){
        this.actionService.doAction({
                id: "inventory_stock_dashboard_odoo.dashboard_action",
                type: "ir.actions.client",
                tag: "inventory_dashboard_tag",
                name: _t("Inventory Dashboard"),
            },
            { clearBreadcrumbs: true }
        );
    }

    get_purchase_dashboard(){
        this.actionService.doAction({
                id: "purchase_dashboard_advanced.action_dashboard_purchase",
                type: "ir.actions.client",
                tag: "purchase_dashboard",
                name: _t("Inventory Dashboard"),
            },
            { clearBreadcrumbs: true }
        );
    }

    get_hrms_dashboard(){
        this.actionService.doAction({
                id: "hrms_dashboard.hr_action_dashboard",
                type: "ir.actions.client",
                tag: "hr_dashboard",
                name: _t("HRMS Dashboard"),
            },
            { clearBreadcrumbs: true }
        );
    }

    get_accounting_dashboard(){
        this.actionService.doAction({
                id: "odoo_accounting_dashboard.accounting_dashboard_action",
                type: "ir.actions.client",
                tag: "accounting_dashboard_tags",
                name: _t("Accounting Dashboard"),
            },
            { clearBreadcrumbs: true }
        );
    }

    _onClickBtn(event) {
        const location = event.currentTarget.dataset.location;
        if (!location) {
            console.error("Location not specified for the clicked button.");
            return;
        }
         this.actionService.doAction({
            name: _t('POS Tree View'),
            type: 'ir.actions.act_window',
            res_model: 'pos.order',
            views: [[false, "tree"]],
            domain: [['company_id.name', '=', location]],
            view_mode: "tree",
            target: 'current',
            context: {}
        });

    }
}
AllDashboardTiles.template = "AllDashboardTile"
registry.category("actions").add("all_dashboard_tiles", AllDashboardTiles)