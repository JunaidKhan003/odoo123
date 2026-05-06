from odoo.exceptions import AccessDenied
from odoo.http import Controller, request, route, Response


class FecDownloadController(Controller):

    def download_fec(self, wizard_id, company_id):
        """
        DEPRECATED: loses the information of which companies are selected
        and only return the report for the current company, without branches
        """
        company_id = int(company_id)
        if company_id not in request.env.user.company_ids.ids:
            raise AccessDenied()
        wizard = request.env['account.fr.fec'].with_company(company_id).browse(wizard_id)
        return Response(
            wizard._get_fec_stream(),
            headers=[
                ('Content-Type', 'text/csv'),
                ('Content-Disposition', f'attachment; filename={wizard.filename};')
            ],
            direct_passthrough=True
        )

    @route('/download/fec_file/<int:wizard_id>', type='http', auth='user')
    def download_fec_with_branches(self, wizard_id, company_id, accessible_branch_ids=''):
        company_id = int(company_id)
        if company_id not in request.env.user.company_ids.ids:
            raise AccessDenied()
        accessible_branch_ids = list(map(int, accessible_branch_ids.replace(',', ' ').split()))
        if set(accessible_branch_ids) - set(request.env.user.company_ids.ids):
            raise AccessDenied()
        wizard = request.env['account.fr.fec']\
            .with_company(company_id)\
            .with_context({'allowed_company_ids': accessible_branch_ids})\
            .browse(wizard_id)
        return Response(
            wizard._get_fec_stream(),
            headers=[
                ('Content-Type', 'text/csv'),
                ('Content-Disposition', f'attachment; filename={wizard.filename};')
            ],
            direct_passthrough=True
        )
