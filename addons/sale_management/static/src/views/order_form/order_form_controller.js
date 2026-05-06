import { FormController } from "@web/views/form/form_controller";

import { SaleTemplateDropdown } from "../components/template_dropdown";

export class SaleManagementOrderFormController extends FormController {
    static components = {
        ...FormController.components,
        SaleTemplateDropdown,
    };
}
