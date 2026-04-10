import { Plugin } from "../plugin";
import { registry } from "@web/core/registry";
import { NodeInfo } from "./node_models";

export class NodeInfoPlugin extends Plugin {
    static id = "nodeInfo";
    static shared = [
        "createReferenceTreeWalker",
        "createTemplateNode",
        "getNodeInfo",
        "processChildNodes",
    ];

    setup() {
        this.referenceToInfo = new WeakMap();
    }

    processChildNodes(node, callback = () => {}) {
        const nodes = [];
        let child = node.firstChild;
        while (child) {
            const currentChild = child;
            child = child.nextSibling;
            if (![Node.ELEMENT_NODE, Node.TEXT_NODE].includes(currentChild.nodeType)) {
                continue;
            }
            if (callback(currentChild) !== false) {
                nodes.push(currentChild);
            }
        }
        return nodes;
    }

    createTemplateNode(nodeInfo) {
        const { referenceNode } = nodeInfo;
        const templateNode =
            referenceNode === this.config.reference
                ? this.config.referenceDocument.createDocumentFragment()
                : referenceNode.cloneNode();
        return this.processThrough("template_node_processors", templateNode, nodeInfo);
    }

    /**
     * Get nodeInfo related to a reference node or its related vNode.
     *
     * @param {Node} node referenceNode or vNode
     * @returns {NodeInfo} nodeInfo
     */
    getNodeInfo(node) {
        let nodeInfo;
        if (this.config.referenceDocument.contains(node)) {
            nodeInfo = this.referenceToInfo.get(node);
            if (!nodeInfo) {
                nodeInfo = new NodeInfo({ referenceNode: node });
                this.referenceToInfo.set(node, nodeInfo);
            }
        }
        if (!nodeInfo) {
            // TODO EGGMAIL: error handling
            throw new Error(
                "The provided node can not be associated with an emailHtmlConversion nodeInfo."
            );
        }
        return nodeInfo;
    }

    createReferenceTreeWalker(filter = () => NodeFilter.FILTER_ACCEPT) {
        return this.config.referenceDocument.createTreeWalker(
            this.config.reference,
            NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT,
            filter
        );
    }
}

registry.category("mail-html-conversion-core-plugins").add(NodeInfoPlugin.id, NodeInfoPlugin);
