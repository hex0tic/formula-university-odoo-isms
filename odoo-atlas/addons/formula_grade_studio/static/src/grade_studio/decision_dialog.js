/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";

/**
 * Reject dialog: the server requires a non-empty review note before action_reject,
 * so the note is collected here and submitted with the rejection in one request.
 */
export class GradeDecisionDialog extends Component {
    static template = "formula_grade_studio.DecisionDialog";
    static components = { Dialog };
    static props = {
        title: String,
        body: String,
        confirmLabel: String,
        onConfirm: Function,
        close: Function,
    };

    setup() {
        this.state = useState({ note: "", error: "", submitting: false });
        this.labels = {
            noteLabel: _t("Татгалзсан үндэслэл"),
            notePlaceholder: _t("Татгалзсан шалтгаанаа тодорхой бичнэ үү."),
            cancel: _t("Болих"),
            required: _t("Татгалзсан үндэслэлээ бичнэ үү."),
            submitting: _t("Хадгалж байна…"),
            unavailable: _t("Хүсэлтийн төлөв өөрчлөгдсөн байна. Цонхыг хааж, хүсэлтээ дахин шалгана уу."),
            failed: _t("Татгалзах шийдвэрийг хадгалж чадсангүй."),
        };
    }

    async confirm() {
        if (this.state.submitting) {
            return;
        }
        const note = (this.state.note || "").trim();
        if (!note) {
            this.state.error = this.labels.required;
            return;
        }
        this.state.submitting = true;
        this.state.error = "";
        try {
            if (await this.props.onConfirm(note)) {
                this.props.close();
            } else {
                this.state.error = this.labels.unavailable;
            }
        } catch (error) {
            this.state.error = error.data?.message || this.labels.failed;
        } finally {
            this.state.submitting = false;
        }
    }
}
