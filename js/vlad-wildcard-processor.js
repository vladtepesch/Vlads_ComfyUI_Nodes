import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const getWidgetInput = (widget) => widget.inputEl ?? widget.element?.querySelector?.("input, textarea");

api.addEventListener("vlad-wildcard-feedback", (event) => {
    const node = app.graph._nodes_by_id[event.detail.node_id];
    const widget = node?.widgets.find((item) => item.name === event.detail.widget_name);
    if (widget) {
        widget.value = event.detail.value;
        if (widget.name === "mode") {
            widget.callback?.(event.detail.value, app.canvas, node);
        }
        node.setDirtyCanvas(true, true);
        node._vladUpdateCombinationCount?.();
    }
});

app.registerExtension({
    name: "Vlad.WildcardProcessor",
    nodeCreated(node) {
        if (node.comfyClass !== "VladWildcardProcessor") return;

        const getWidget = (name) => node.widgets.find((widget) => widget.name === name);
        const promptWidget = getWidget("wildcard_text");
        const populatedWidget = getWidget("populated_text");
        const modeWidget = getWidget("mode");
        const wildcardWidget = getWidget("Select to add Wildcard");
        const countWidget = getWidget("Combination count");
        if (!promptWidget || !populatedWidget || !modeWidget || !wildcardWidget || !countWidget) {
            console.error("[Vlad Wildcard Processor] Expected prompt, selector, and count widgets were not created.");
            return;
        }
        const promptInput = getWidgetInput(promptWidget);
        const populatedInput = getWidgetInput(populatedWidget);
        const countInput = getWidgetInput(countWidget);

        const placeholder = "Select the Wildcard to add to the text";
        let countTimer;
        let countRequest = 0;
        let selectedWildcard;

        const updateCombinationCount = () => {
            clearTimeout(countTimer);
            const requestId = ++countRequest;
            countTimer = setTimeout(async () => {
                const text = modeWidget.value === "populate" || modeWidget.value === true
                    ? promptWidget.value
                    : populatedWidget.value;
                countWidget.value = "Counting...";
                try {
                    const response = await api.fetchApi("/vlad_wildcard/combinations", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ text }),
                    });
                    const result = await response.json();
                    if (requestId !== countRequest) return;
                    if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
                    countWidget.value = BigInt(result.count).toLocaleString();
                } catch (error) {
                    if (requestId === countRequest) {
                        countWidget.value = "Unavailable";
                        console.error("[Vlad Wildcard Processor] Cannot count combinations:", error);
                    }
                }
                node.setDirtyCanvas(true, true);
            }, 500);
        };
        node._vladUpdateCombinationCount = updateCombinationCount;

        promptInput?.setAttribute("placeholder", "Wildcard Prompt (User input)");
        populatedInput?.setAttribute("placeholder", "Populated Prompt");
        if (countInput) {
            countInput.readOnly = true;
            countInput.setAttribute("readonly", "");
        }

        for (const widget of [promptWidget, populatedWidget]) {
            const callback = widget.callback;
            widget.callback = function (...args) {
                callback?.apply(this, args);
                updateCombinationCount();
            };
            getWidgetInput(widget)?.addEventListener("input", updateCombinationCount);
            getWidgetInput(widget)?.addEventListener("change", updateCombinationCount);
        }

        const updateMode = () => {
            const input = getWidgetInput(populatedWidget);
            if (input) {
                input.disabled = modeWidget.value === "populate" || modeWidget.value === true;
            }
        };
        const modeCallback = modeWidget.callback;
        modeWidget.callback = function (...args) {
            modeCallback?.apply(this, args);
            updateMode();
            updateCombinationCount();
        };
        const configure = node.onConfigure;
        node.onConfigure = function (...args) {
            const result = configure?.apply(this, args);
            updateMode();
            updateCombinationCount();
            return result;
        };
        updateMode();

        Object.defineProperty(wildcardWidget, "value", {
            set(value) {
                if (value !== placeholder) selectedWildcard = value;
            },
            get() {
                return placeholder;
            },
        });
        wildcardWidget.serializeValue = () => placeholder;
        wildcardWidget.callback = (value) => {
            const selected = value !== placeholder ? value : selectedWildcard;
            selectedWildcard = undefined;
            if (selected) {
                const text = `${promptWidget.value}${promptWidget.value ? ", " : ""}${selected}`;
                promptWidget.value = text;
                if (promptInput) promptInput.value = text;
                promptWidget.callback?.(text, app.canvas, node);
                node.setDirtyCanvas(true, true);
                updateCombinationCount();
            }
        };
        updateCombinationCount();
    },
});
