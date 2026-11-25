import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

let layoutStyle = document.getElementById("vlad-wildcard-combination-count-layout");
if (!layoutStyle) {
    layoutStyle = document.createElement("style");
    layoutStyle.id = "vlad-wildcard-combination-count-layout";
    document.head.append(layoutStyle);
}
layoutStyle.textContent = `
    .lg-node-widgets:has([data-widget-name="combination_count"]) {
        grid-template-rows: auto minmax(min-content, 120px) min-content min-content min-content min-content min-content !important;
    }
`;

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
        const multiplicityWidget = getWidget("multiplicity");
        if (!promptWidget || !populatedWidget || !modeWidget || !wildcardWidget || !multiplicityWidget) {
            console.error("[Vlad Wildcard Processor] Expected node widgets were not created.");
            return;
        }
        // Legacy DOM widget rows reserve 20px outside the element's height.
        populatedWidget.options.getMaxHeight = () => 140;

        const countDisplay = document.createElement("div");
        const countLabel = document.createElement("span");
        const countValue = document.createElement("span");
        countLabel.textContent = "Combination count";
        countValue.textContent = "1";
        countValue.setAttribute("aria-live", "polite");
        countDisplay.style.display = "flex";
        countDisplay.style.justifyContent = "space-between";
        countDisplay.style.borderRadius = "4px";
        countDisplay.style.color = "var(--input-text, #ddd)";
        countDisplay.append(countLabel, countValue);
        node.addDOMWidget("combination_count", "div", countDisplay, {
            serialize: false,
            hideOnZoom: false,
            getMinHeight: () => 40,
            getMaxHeight: () => 40,
        });
        node.setDirtyCanvas(true, true);
        const promptInput = getWidgetInput(promptWidget);
        const populatedInput = getWidgetInput(populatedWidget);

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
                const multiplicity = multiplicityWidget.value;
                countValue.textContent = "Counting...";
                try {
                    const response = await api.fetchApi("/vlad_wildcard/combinations", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ text, multiplicity }),
                    });
                    const result = await response.json();
                    if (requestId !== countRequest) return;
                    if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
                    countValue.textContent = BigInt(result.count).toLocaleString();
                } catch (error) {
                    if (requestId === countRequest) {
                        countValue.textContent = "Unavailable";
                        console.error("[Vlad Wildcard Processor] Cannot count combinations:", error);
                    }
                }
                node.setDirtyCanvas(true, true);
            }, 500);
        };
        node._vladUpdateCombinationCount = updateCombinationCount;

        promptInput?.setAttribute("placeholder", "Wildcard Prompt (User input)");
        populatedInput?.setAttribute("placeholder", "Populated Prompt");

        for (const widget of [promptWidget, populatedWidget, multiplicityWidget]) {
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
