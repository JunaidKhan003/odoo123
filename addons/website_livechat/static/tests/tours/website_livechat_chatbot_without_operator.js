import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("website_livechat.chatbot_without_operator", {
    steps: () => [
        {
            trigger: ".o-livechat-root:shadow .o-livechat-LivechatButton",
            run: "click",
        },
        { trigger: ".o-livechat-root:shadow .o-mail-Message:contains(Choose an option)" },
        {
            trigger: ".o-livechat-root:shadow li:contains(Option A)",
            run: "click",
        },
        { trigger: ".o-livechat-root:shadow span:contains(This conversation has ended.)" },
    ],
});
