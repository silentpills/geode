import { useLayoutEffect, useRef } from "react";
import Quill from "quill";
import "quill/dist/quill.snow.css";

import { sanitizeRichText } from "@utils/richText";

interface QuillTextProps {
    value: string;
    setValue: (value: string) => void;
    clase: string;
}

// Quill 2 renders bullets and numbers in a shared <ol>, and code lines in
// <div>s. Restore GeoDE's API and PDF markup without editing the live DOM.
function commentHtml(editor: Quill): string {
    const copy = editor.root.cloneNode(true) as HTMLElement;
    copy.querySelectorAll(".ql-ui, .ql-cursor").forEach((node) => node.remove());
    for (const list of copy.querySelectorAll("ol")) {
        const groups = document.createDocumentFragment();
        let group: HTMLElement | undefined;
        for (const item of Array.from(list.children)) {
            const tag = item.getAttribute("data-list") === "ordered" ? "ol" : "ul";
            if (!group || group.localName !== tag) {
                group = document.createElement(tag);
                groups.append(group);
            }
            group.append(item);
        }
        list.replaceWith(groups);
    }
    for (const block of copy.querySelectorAll(".ql-code-block-container")) {
        const pre = document.createElement("pre");
        pre.className = "ql-syntax";
        pre.textContent = Array.from(block.children, (line) => line.textContent).join("\n") + "\n";
        block.replaceWith(pre);
    }
    return sanitizeRichText(copy.innerHTML);
}

const QuillText = ({ value, setValue, clase }: QuillTextProps) => {
    const host = useRef<HTMLDivElement>(null);
    const editor = useRef<Quill | null>(null);
    const onChange = useRef(setValue);
    const lastValue = useRef<string | undefined>(undefined);

    // AddVisitModal supplies a fresh callback on each render.
    useLayoutEffect(() => {
        onChange.current = setValue;
    }, [setValue]);

    useLayoutEffect(() => {
        const container = host.current!;
        const quill = new Quill(container.appendChild(document.createElement("div")), {
            theme: "snow",
            formats: [
                "bold", "italic", "strike", "underline", "code", "code-block",
                "list", "blockquote", "size", "link",
            ],
            modules: {
                toolbar: [
                    ["bold", "italic", "strike"],
                    ["code-block"],
                    [{ list: "ordered" }, { list: "bullet" }],
                    ["blockquote"],
                    [{ size: ["small", false, "large", "huge"] }],
                ],
            },
        });
        editor.current = quill;
        const publish = () => {
            const html = commentHtml(quill);
            lastValue.current = html;
            onChange.current(html);
        };
        quill.on("text-change", publish);
        return () => {
            quill.off("text-change", publish);
            container.replaceChildren();
            editor.current = null;
            lastValue.current = undefined;
        };
    }, []);

    useLayoutEffect(() => {
        const quill = editor.current;
        if (!quill || value === lastValue.current) return;
        // External loads (including clearing a form) start a new undo history.
        // Never reload the editor in response to its own keystrokes.
        quill.setContents(quill.clipboard.convert({ html: sanitizeRichText(value) }), "silent");
        quill.history.clear();
        lastValue.current = value;
    }, [value]);

    return (
        <div
            ref={host}
            className={`quill ${clase}`}
            dir="ltr"
            style={{ textAlign: "left" }}
            onMouseDown={(event) => {
                if ((event.target as Element).closest(".ql-toolbar")) event.preventDefault();
            }}
        />
    );
};

export default QuillText;
