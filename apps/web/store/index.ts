/**
 * store/index.ts — barrel export.
 *
 * Import stores from here:
 *   import { useAuthStore, useUiStore } from "@/store";
 */

export { useAuthStore } from "./auth.store";
export { useUiStore } from "./ui.store";
export { useToastStore } from "./toast.store";
export type { ToastItem, ToastVariant } from "./toast.store";
export { useWizardStore, WIZARD_STEPS, WIZARD_CONSTANTS, WIZARD_STEP_COUNT } from "./wizard.store";
export type { WizardState, WizardActions, WizardPreferences, WizardStepIndex } from "./wizard.store";
export { useGenerationStore, selectDaysArray, selectLastError } from "./generation.store";
export type { GenerationState, GenerationActions } from "./generation.store";
export { useSettingsStore } from "./settings.store";
export type { ThemeOption, TravelPreferences, NotificationSettings } from "./settings.store";
