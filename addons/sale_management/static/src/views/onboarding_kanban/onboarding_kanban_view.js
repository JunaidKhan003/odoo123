import { patch } from '@web/core/utils/patch';
import { saleKanbanView } from '@sale/views/sale_onboarding_kanban/sale_onboarding_kanban_view';
import { SaleManagementFileUploadKanbanController } from '../file_upload_kanban/file_upload_kanban_controller';

patch(saleKanbanView, {
    Controller: SaleManagementFileUploadKanbanController,
    buttonTemplate: 'sale_management.SaleManagementTemplateKanbanView.Buttons',
});

export const saleManagementOnboardingKanbanView = saleKanbanView;
