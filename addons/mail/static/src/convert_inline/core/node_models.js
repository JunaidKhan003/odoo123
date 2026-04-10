import { renderToElement } from "@web/core/utils/render";
import { StyleInfo } from "./style_models";
import { renderAttributes } from "./utils";

export class NodeInfo {
    hasLayoutStrategy = false;
    isDiscarded = false;

    constructor({ referenceNode }) {
        // node from this.config.reference
        this.referenceNode = referenceNode;
    }

    defineLayoutStrategy({ pluginId, isDiscarded = false } = {}) {
        this.hasLayoutStrategy = true;
        this.isDiscarded = isDiscarded;
        this.pluginId = pluginId;
    }
}

export class NodeAnalysis {
    children = [];
    nodeInfos = [];
    analysis = {};

    /**
     * TODO EGGMAIL: define other identities (eg fragment + related ElementIdentity/TextIdentity + mapping?)
     */
    constructor({ identity } = {}) {
        this.identity = identity;
    }
}

export class ElementIdentity {
    tag;
    styleInfo = new StyleInfo();
    attributes = {};
    classNames = new Set();

    constructor(options) {
        this.setAttributes(options);
    }

    setAttributes({ attributes = {}, classNames = "", style = {} } = {}) {
        Object.assign(this.attributes, attributes);
        if (typeof classNames === "string") {
            classNames = classNames.split(" ").filter(Boolean);
        }
        this.classNames = this.classNames.union(new Set(classNames));
        this.styleInfo.merge(StyleInfo.from(style), this.styleInfo.maxSequence);
    }

    renderAttributes() {
        return renderAttributes({
            attributes: this.attributes,
            classNames: this.classNames,
            styleInfo: this.styleInfo,
        });
    }

    render() {
        renderToElement("mail.ElementIdentity", { identity: this });
    }
}

export class TextIdentity {
    content;

    constructor({ content } = {}) {
        this.content = content;
    }
}
