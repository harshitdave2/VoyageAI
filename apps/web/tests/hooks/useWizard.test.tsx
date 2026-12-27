/**
 * tests/hooks/useWizard.test.tsx
 *
 * Tests for the useWizard hook — computed helpers, navigation delegation,
 * and budget feasibility calculations.
 */

import { describe, it, expect, beforeEach } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { useWizardStore } from "@/store/wizard.store";
import { useWizard } from "@/hooks/useWizard";
import { WIZARD_CONSTANTS } from "@/store";

beforeEach(() => {
  act(() => {
    useWizardStore.getState().reset();
  });
});

describe("useWizard — field access", () => {
  it("exposes origin_city from the store", () => {
    act(() => useWizardStore.getState().setRoute("Pune", "Bangalore"));
    const { result } = renderHook(() => useWizard());
    expect(result.current.origin_city).toBe("Pune");
    expect(result.current.destination_city).toBe("Bangalore");
  });

  it("exposes num_travelers from the store", () => {
    act(() => useWizardStore.getState().setTravelers(3));
    const { result } = renderHook(() => useWizard());
    expect(result.current.num_travelers).toBe(3);
  });

  it("exposes preferences from the store", () => {
    act(() => useWizardStore.getState().setTransportModes(["flight"]));
    const { result } = renderHook(() => useWizard());
    expect(result.current.preferences.transport_modes).toEqual(["flight"]);
  });
});

describe("useWizard — isStepComplete", () => {
  it("returns false for steps not yet completed", () => {
    const { result } = renderHook(() => useWizard());
    expect(result.current.isStepComplete(0)).toBe(false);
  });

  it("returns true for completed steps", () => {
    act(() => useWizardStore.getState().completeStep(1));
    const { result } = renderHook(() => useWizard());
    expect(result.current.isStepComplete(1)).toBe(true);
  });
});

describe("useWizard — isStepAccessible", () => {
  it("step 0 is always accessible", () => {
    const { result } = renderHook(() => useWizard());
    expect(result.current.isStepAccessible(0)).toBe(true);
  });

  it("step N is accessible when all prior steps are complete", () => {
    act(() => {
      useWizardStore.getState().completeStep(0);
      useWizardStore.getState().completeStep(1);
    });
    const { result } = renderHook(() => useWizard());
    expect(result.current.isStepAccessible(2)).toBe(true);
  });

  it("step N is NOT accessible when prior steps are incomplete", () => {
    act(() => {
      useWizardStore.getState().completeStep(0);
      // step 1 not completed
    });
    const { result } = renderHook(() => useWizard());
    expect(result.current.isStepAccessible(2)).toBe(false);
  });
});

describe("useWizard — minBudget", () => {
  it("returns null when num_days is null", () => {
    const { result } = renderHook(() => useWizard());
    expect(result.current.minBudget).toBeNull();
  });

  it("computes correct minimum for 3 days, 2 travelers", () => {
    act(() => {
      useWizardStore.getState().setDates({
        departure_date: "2026-09-01",
        return_date: null,
        num_days: 3,
      });
      useWizardStore.getState().setTravelers(2);
    });
    const { result } = renderHook(() => useWizard());
    const expected = WIZARD_CONSTANTS.MIN_DAILY_BUDGET_PER_PERSON * 3 * 2;
    expect(result.current.minBudget).toBe(expected);
  });

  it("computes correct minimum for 5 days, 1 traveler", () => {
    act(() => {
      useWizardStore.getState().setDates({
        departure_date: "2026-09-01",
        return_date: null,
        num_days: 5,
      });
      useWizardStore.getState().setTravelers(1);
    });
    const { result } = renderHook(() => useWizard());
    expect(result.current.minBudget).toBe(500 * 5 * 1);
  });
});

describe("useWizard — budgetError", () => {
  it("returns null when budget >= minimum", () => {
    act(() => {
      useWizardStore.getState().setDates({ departure_date: "2026-09-01", return_date: null, num_days: 3 });
      useWizardStore.getState().setTravelers(1);
      useWizardStore.getState().setBudget(5000); // 5000 >= 500*3*1 = 1500 ✓
    });
    const { result } = renderHook(() => useWizard());
    expect(result.current.budgetError).toBeNull();
  });

  it("returns an error string when budget < minimum", () => {
    act(() => {
      useWizardStore.getState().setDates({ departure_date: "2026-09-01", return_date: null, num_days: 5 });
      useWizardStore.getState().setTravelers(2);
      useWizardStore.getState().setBudget(1000); // 1000 < 500*5*2 = 5000 ✗
    });
    const { result } = renderHook(() => useWizard());
    expect(result.current.budgetError).toBeTruthy();
    expect(result.current.budgetError).toContain("₹5,000");
  });
});

describe("useWizard — hasDraft", () => {
  it("hasDraft is false at initial state", () => {
    const { result } = renderHook(() => useWizard());
    expect(result.current.hasDraft).toBe(false);
  });

  it("hasDraft is true when origin_city is set", () => {
    act(() => useWizardStore.getState().setRoute("Kolkata", ""));
    const { result } = renderHook(() => useWizard());
    expect(result.current.hasDraft).toBe(true);
  });

  it("hasDraft is true when departure_date is set", () => {
    act(() =>
      useWizardStore.getState().setDates({
        departure_date: "2026-10-01",
        return_date: null,
        num_days: null,
      })
    );
    const { result } = renderHook(() => useWizard());
    expect(result.current.hasDraft).toBe(true);
  });

  it("hasDraft is false when only default values changed (budget=25000, travelers=1)", () => {
    act(() => {
      useWizardStore.getState().setBudget(25000);
      useWizardStore.getState().setTravelers(1);
    });
    const { result } = renderHook(() => useWizard());
    expect(result.current.hasDraft).toBe(false);
  });
});

describe("useWizard — navigation actions", () => {
  it("goToStep changes currentStep", () => {
    const { result } = renderHook(() => useWizard());
    act(() => result.current.goToStep(4));
    expect(result.current.currentStep).toBe(4);
  });

  it("nextStep increments step and marks current step complete", () => {
    const { result } = renderHook(() => useWizard());
    act(() => {
      result.current.goToStep(0);
      result.current.nextStep();
    });
    expect(result.current.currentStep).toBe(1);
    expect(result.current.completedSteps).toContain(0);
  });

  it("prevStep decrements step", () => {
    const { result } = renderHook(() => useWizard());
    act(() => {
      result.current.goToStep(3);
      result.current.prevStep();
    });
    expect(result.current.currentStep).toBe(2);
  });
});
