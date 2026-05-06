import { _t } from "@web/core/l10n/translation";
import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import OrderPaymentValidation from "@point_of_sale/app/utils/order_payment_validation";
import { markup } from "@odoo/owl";
import { patch } from "@web/core/utils/patch";

patch(OrderPaymentValidation.prototype, {
    shouldDownloadInvoice() {
        // For SA companies the PDF is deferred (generated on demand). Skip the
        // automatic post-checkout download so the cashier is never presented
        // with a proforma instead of the real invoice.
        if (this.order?.isSACompany()) {
            return false;
        }
        return super.shouldDownloadInvoice();
    },
    async finalizeValidation() {
        await super.finalizeValidation(...arguments);

        // note: isSACompany guarantees order.is_to_invoice()
        // expect for cases like deposit and settlement
        // Skip if invoice is not mandatory(Ex: settlement)
        // Skips entirely if journal is not onboarded or electronic invoicing is not selected
        if (
            this.order.isInvoiceMandatoryForSA() &&
            this.order.finalized &&
<<<<<<< 5bd0484b4108c17f41d6060088c88485bdd653a6
            !this.order.l10n_sa_invoice_qr_code_str &&
            !["accepted", "warning"].includes(this.order.l10n_sa_invoice_edi_state)
||||||| 4b6bc6572a7a65106210328d4f2e10d1bb29a9d8
            !this.order.l10n_sa_invoice_qr_code_str
=======
            this.order.l10n_sa_invoice_edi_state === "error"
>>>>>>> dcb869fa2289c551a754a13f0c98bdb21b220542
        ) {
            const orderError = _t(
                "%s by going to Backend > Orders > Invoice",
                this.order.pos_reference
            );
            const href = `/odoo/customer-invoices/${this.order?.raw?.account_move}`;
            const link = markup`<a target="_blank" href=${href} class="text-info fw-bolder">${_t(
                "Invoice"
            )}</a>`;
            const errorInfo = this.order.raw.account_move ? link : orderError;
            const message = _t(
                `The Receipt and Invoice generated here are not valid documents as there is ` +
                    `an error in their processing. You need to resolve the errors first in %s` +
                    `. Upon Successful submission, you can reprint the Invoice and the Receipt.`,
                errorInfo
            );

            this.pos.dialog.add(ConfirmationDialog, {
                title: _t("ZATCA Validation Error"),
                body: message,
            });
        }
    },

    async validateOrder(isForceValidate) {
        const order = this.order;
        // the isAnySettleLine() is only available if enterprise:pos_settle_due module is installed
        const settleLineCount = order.lines.filter((line) => line.isAnySettleLine?.()).length;
        if (settleLineCount && settleLineCount !== order.lines.length) {
            return this.pos.dialog.add(AlertDialog, {
                title: _t("Settlement Error"),
                body: _t(
                    "Please remove the new order lines from the order to proceed with the settlement."
                ),
            });
        }
        await super.validateOrder(...arguments);
    },
});
