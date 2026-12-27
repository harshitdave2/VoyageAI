"use client";

import { Switch, type SwitchProps } from "@/components/ui/Switch";

export interface ToggleSettingProps extends SwitchProps {
  id: string;
  label: string;
  description?: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export function ToggleSetting(props: ToggleSettingProps) {
  return (
    <div className="py-2">
      <Switch {...props} />
    </div>
  );
}
