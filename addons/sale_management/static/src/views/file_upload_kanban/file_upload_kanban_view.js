import { saleFileUploadKanbanView } from '@sale/views/sale_file_upload_kanban/sale_file_upload_kanban_view';
import { patch } from '@web/core/utils/patch';
import { SaleManagementFileUploadKanbanController } from './file_upload_kanban_controller';

patch(saleFileUploadKanbanView, {
    Controller: SaleManagementFileUploadKanbanController,
    buttonTemplate: 'sale_management.SaleManagementTemplateKanbanView.Buttons',
});

export const saleManagementFileUploadKanbanView = saleFileUploadKanbanView;
