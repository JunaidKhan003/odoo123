import { Component, useRef } from "@odoo/owl";

export class WhiteboardPopover extends Component {
    static template = "html_editor.whiteboardPopover";
    static props = {
        close: Function,
        apply: Function,
    };

    setup() {
        this.urlRef = useRef("url");
    }

    onKeydown(ev) {
        if (ev.key === "Escape") {
            this.props.close();
        }
    }

    onKeydownEnter(ev) {
        if (ev.key === "Enter") {
            this.onClickApply();
        }
    }

    onClickApply() {
        const url = this.urlRef.el.value.trim();
        const error = this.props.apply(url);
        if (error) {
            // TODO display error - put in state ?
            return;
        }
        this.props.close();
    }
}
