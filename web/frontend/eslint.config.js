import js from "@eslint/js";
import tsPlugin from "@typescript-eslint/eslint-plugin";
import { defineConfig, globalIgnores } from "eslint/config";
import reactHooks from "eslint-plugin-react-hooks";
import { reactRefresh } from "eslint-plugin-react-refresh";
import globals from "globals";

export default defineConfig(
    globalIgnores(["dist/"]),
    {
        files: ["**/*.{ts,tsx}"],
        extends: [js.configs.recommended, tsPlugin.configs["flat/recommended"]],
        languageOptions: {
            ecmaVersion: 2020,
            globals: globals.browser,
        },
        linterOptions: { reportUnusedDisableDirectives: "error" },
        plugins: {
            "react-hooks": reactHooks,
            "react-refresh": reactRefresh.plugin,
        },
        rules: {
            "@typescript-eslint/no-explicit-any": "off",
            // Keep the original Hooks checks. Compiler rules need a separate review.
            "react-hooks/rules-of-hooks": "error",
            "react-hooks/exhaustive-deps": "warn",
            "react-refresh/only-export-components": [
                "warn",
                { allowConstantExport: true },
            ],
        },
    },
);
