import { patch } from '@web/core/utils/patch';
import { SaleListView } from '@sale/views/sale_onboarding_list/sale_onboarding_list_view';
import { SaleManagementFileUploadListController } from '../file_upload_list/file_upload_list_controller';

patch(SaleListView, {
    Controller: SaleManagementFileUploadListController,
    buttonTemplate: 'sale_management.SaleManagementTemplateListView.Buttons',
});

export const saleManagementOnboardingListView = SaleListView;
