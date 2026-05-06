import { SaleFileUploadListController as BaseSaleFileUploadListController } from '@sale/views/sale_file_upload_list/sale_file_upload_list_controller';
import { SaleTemplateDropdown } from '@sale_management/views/components/template_dropdown';
import { patch } from '@web/core/utils/patch';

patch(BaseSaleFileUploadListController, {
    components: {
        ...BaseSaleFileUploadListController.components,
        SaleTemplateDropdown,
    },
});

export const SaleManagementFileUploadListController = BaseSaleFileUploadListController;
