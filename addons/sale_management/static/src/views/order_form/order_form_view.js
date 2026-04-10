import { registry } from "@web/core/registry";
import { formView } from "@web/views/form/form_view";

import { SaleManagementOrderFormController } from "./order_form_controller";

export const saleManagementOrderFormView = {
    ...formView,
    Controller: SaleManagementOrderFormController,
    buttonTemplate: "sale_management.SaleManagementOrderFormView.Buttons",
};

registry.category("views").add("sale_order_form", saleManagementOrderFormView);
