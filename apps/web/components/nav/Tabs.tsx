/**
 * Tabs — accessible tab panel component.
 *
 * Keyboard: ← → navigate tabs, Home/End jump to first/last.
 * ARIA: role="tablist", "tab", "tabpanel" with proper associations.
 *
 * Usage:
 *   <Tabs defaultTab="overview">
 *     <Tabs.List>
 *       <Tabs.Tab id="overview">Overview</Tabs.Tab>
 *       <Tabs.Tab id="itinerary">Itinerary</Tabs.Tab>
 *     </Tabs.List>
 *     <Tabs.Panel id="overview">…content…</Tabs.Panel>
 *     <Tabs.Panel id="itinerary">…content…</Tabs.Panel>
 *   </Tabs>
 */

"use client";

import {
  createContext,
  useContext,
  useState,
  useRef,
  useEffect,
  type ReactNode,
  type KeyboardEvent,
} from "react";
import { cn } from "@/lib/utils/cn";

// ---------------------------------------------------------------------------
// Context
// ---------------------------------------------------------------------------

interface TabsContext {
  activeTab: string;
  setActiveTab: (id: string) => void;
  tabIds: string[];
  registerTab: (id: string) => void;
}

const TabsCtx = createContext<TabsContext | null>(null);

function useTabsCtx() {
  const ctx = useContext(TabsCtx);
  if (!ctx) throw new Error("Tab/TabsList/TabsPanel must be used inside <Tabs>");
  return ctx;
}

// ---------------------------------------------------------------------------
// Root
// ---------------------------------------------------------------------------

export interface TabsProps {
  defaultTab?: string;
  activeTab?: string;
  onTabChange?: (id: string) => void;
  children: ReactNode;
  className?: string;
}

export function Tabs({ defaultTab, activeTab: controlledTab, onTabChange, children, className }: TabsProps) {
  const [internalTab, setInternalTab] = useState(defaultTab ?? "");
  const [tabIds, setTabIds] = useState<string[]>([]);

  const activeTab = controlledTab ?? internalTab;

  function setActiveTab(id: string) {
    setInternalTab(id);
    onTabChange?.(id);
  }

  function registerTab(id: string) {
    setTabIds((prev) => (prev.includes(id) ? prev : [...prev, id]));
  }

  return (
    <TabsCtx.Provider value={{ activeTab, setActiveTab, tabIds, registerTab }}>
      <div className={cn("flex flex-col", className)}>{children}</div>
    </TabsCtx.Provider>
  );
}

// ---------------------------------------------------------------------------
// Tab List
// ---------------------------------------------------------------------------

export function TabsList({ children, className }: { children: ReactNode; className?: string }) {
  const listRef = useRef<HTMLDivElement>(null);

  function handleKeyDown(e: KeyboardEvent<HTMLDivElement>) {
    const tabs = listRef.current?.querySelectorAll<HTMLButtonElement>('[role="tab"]:not([disabled])');
    if (!tabs) return;
    const arr = Array.from(tabs);
    const current = document.activeElement as HTMLButtonElement;
    const idx = arr.indexOf(current);

    let next: HTMLButtonElement | undefined;
    if (e.key === "ArrowRight") next = arr[(idx + 1) % arr.length];
    if (e.key === "ArrowLeft")  next = arr[(idx - 1 + arr.length) % arr.length];
    if (e.key === "Home")       next = arr[0];
    if (e.key === "End")        next = arr[arr.length - 1];

    if (next) {
      e.preventDefault();
      next.focus();
      next.click();
    }
  }

  return (
    <div
      ref={listRef}
      role="tablist"
      onKeyDown={handleKeyDown}
      className={cn(
        "flex items-center gap-0 border-b border-white/5 overflow-x-auto scrollbar-none",
        className,
      )}
    >
      {children}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Tab button
// ---------------------------------------------------------------------------

export interface TabProps {
  id: string;
  children: ReactNode;
  disabled?: boolean;
  className?: string;
}

export function Tab({ id, children, disabled = false, className }: TabProps) {
  const { activeTab, setActiveTab, registerTab } = useTabsCtx();

  useEffect(() => {
    registerTab(id);
  }, [id, registerTab]);

  const isActive = activeTab === id;

  return (
    <button
      type="button"
      role="tab"
      id={`tab-${id}`}
      aria-selected={isActive}
      aria-controls={`panel-${id}`}
      tabIndex={isActive ? 0 : -1}
      disabled={disabled}
      onClick={() => setActiveTab(id)}
      className={cn(
        "relative shrink-0 px-4 py-3 text-sm font-medium transition-colors duration-150",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-inset",
        "disabled:cursor-not-allowed disabled:opacity-40",
        isActive ? "text-brand-400" : "text-slate-500 hover:text-slate-300",
        className,
      )}
    >
      {children}
      {/* Underline indicator */}
      {isActive && (
        <span
          aria-hidden="true"
          className="absolute bottom-0 inset-x-0 h-0.5 rounded-full bg-brand-400"
        />
      )}
    </button>
  );
}

// ---------------------------------------------------------------------------
// Tab panel
// ---------------------------------------------------------------------------

export interface TabPanelProps {
  id: string;
  children: ReactNode;
  className?: string;
}

export function TabPanel({ id, children, className }: TabPanelProps) {
  const { activeTab } = useTabsCtx();
  const isActive = activeTab === id;

  return (
    <div
      role="tabpanel"
      id={`panel-${id}`}
      aria-labelledby={`tab-${id}`}
      hidden={!isActive}
      tabIndex={0}
      className={cn("focus:outline-none", isActive && "animate-fade-in", className)}
    >
      {isActive ? children : null}
    </div>
  );
}

// Attach as static properties for ergonomic import
Tabs.List  = TabsList;
Tabs.Tab   = Tab;
Tabs.Panel = TabPanel;
