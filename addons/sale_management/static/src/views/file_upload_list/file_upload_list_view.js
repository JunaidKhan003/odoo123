import { saleFileUploadListView } from '@sale/views/sale_file_upload_list/sale_file_upload_list_view';
import { patch } from '@web/core/utils/patch';
import { SaleManagementFileUploadListController } from './file_upload_list_controller';

patch(saleFileUploadListView, {
    Controller: SaleManagementFileUploadListController,
    buttonTemplate: 'sale_management.SaleManagementTemplateListView.Buttons',
});

export const saleManagementFileUploadListView = saleFileUploadListView;
