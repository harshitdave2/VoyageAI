"use client";

import { useSettingsStore, type ThemeOption } from "@/store";
import { ProfileCard } from "./ProfileCard";
import { cn } from "@/lib/utils/cn";

const THEME_OPTIONS: { value: ThemeOption; label: string; icon: string; description: string }[] = [
  {
    value: "dark",
    label: "Dark Theme",
    icon: "🌙",
    description: "Sleek dark aesthetics designed for modern displays and low light",
  },
  {
    value: "light",
    label: "Light Theme",
    icon: "☀️",
    description: "Bright, clean background for high contrast viewing environments",
  },
  {
    value: "system",
    label: "System Default",
    icon: "💻",
    description: "Automatically match your operating system color scheme preference",
  },
];

export function AppearanceSection() {
  const { theme, setTheme } = useSettingsStore();

  return (
    <ProfileCard
      title="Appearance & Theme"
      subtitle="Customize how VoyageAI looks on your device"
    >
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4" role="radiogroup" aria-label="Appearance Theme">
        {THEME_OPTIONS.map((opt) => {
          const isSelected = theme === opt.value;
          return (
            <button
              key={opt.value}
              type="button"
              role="radio"
              aria-checked={isSelected}
              onClick={() => setTheme(opt.value)}
              className={cn(
                "flex flex-col items-start p-4 rounded-xl border text-left transition-all duration-150",
                "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 focus-visible:ring-offset-surface-950",
                isSelected
                  ? "border-brand-500 bg-brand-600/10 shadow-elevation-1"
                  : "border-white/10 bg-surface-900 hover:bg-surface-800 hover:border-white/20"
              )}
            >
              <div className="flex items-center justify-between w-full mb-2">
                <span className="text-2xl" aria-hidden="true">{opt.icon}</span>
                {isSelected && (
                  <span className="h-2 w-2 rounded-full bg-brand-400" aria-hidden="true" />
                )}
              </div>
              <h3 className="text-sm font-semibold text-slate-100">{opt.label}</h3>
              <p className="mt-1 text-xs text-slate-400 line-clamp-2">{opt.description}</p>
            </button>
          );
        })}
      </div>
    </ProfileCard>
  );
}
