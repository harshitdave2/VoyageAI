/**
 * tests/stores/wizard.store.test.ts
 *
 * Unit tests for the wizard Zustand store.
 * Tests state transitions, action correctness, and computed helper state.
 */

import { describe, it, expect, beforeEach } from "vitest";
import { act } from "@testing-library/react";
import { useWizardStore } from "@/store/wizard.store";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function getStore() {
  return useWizardStore.getState();
}

// Reset store before each test
beforeEach(() => {
  act(() => {
    useWizardStore.getState().reset();
  });
});

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe("wizard store — initial state", () => {
  it("starts at step 0 with no completed steps", () => {
    const s = getStore();
    expect(s.currentStep).toBe(0);
    expect(s.completedSteps).toEqual([]);
  });

  it("has sensible defaults for all fields", () => {
    const s = getStore();
    expect(s.origin_city).toBe("");
    expect(s.destination_city).toBe("");
    expect(s.departure_date).toBeNull();
    expect(s.return_date).toBeNull();
    expect(s.num_days).toBeNull();
    expect(s.num_travelers).toBe(1);
    expect(s.total_budget).toBe(25000);
    expect(s.currency).toBe("INR");
  });

  it("has sensible preference defaults", () => {
    const s = getStore();
    expect(s.preferences.transport_modes).toEqual(["train"]);
    expect(s.preferences.accommodation_style).toBe("mid_range");
    expect(s.preferences.dietary).toEqual([]);
    expect(s.preferences.interests).toEqual([]);
    expect(s.preferences.pace).toBe("moderate");
    expect(s.preferences.preferred_seat_class).toBeNull();
    expect(s.preferences.mobility_notes).toBeNull();
  });

  it("has no createdTripId initially", () => {
    expect(getStore().createdTripId).toBeNull();
  });
});

describe("wizard store — navigation", () => {
  it("setStep moves to the given step", () => {
    act(() => useWizardStore.getState().setStep(3));
    expect(getStore().currentStep).toBe(3);
  });

  it("nextStep advances the step and marks previous step complete", () => {
    act(() => {
      useWizardStore.getState().setStep(0);
      useWizardStore.getState().nextStep();
    });
    expect(getStore().currentStep).toBe(1);
    expect(getStore().completedSteps).toContain(0);
  });

  it("nextStep does not go past the last step", () => {
    act(() => {
      useWizardStore.getState().setStep(5);
      useWizardStore.getState().nextStep();
    });
    expect(getStore().currentStep).toBe(5);
  });

  it("prevStep goes back one step", () => {
    act(() => {
      useWizardStore.getState().setStep(3);
      useWizardStore.getState().prevStep();
    });
    expect(getStore().currentStep).toBe(2);
  });

  it("prevStep does not go below 0", () => {
    act(() => {
      useWizardStore.getState().setStep(0);
      useWizardStore.getState().prevStep();
    });
    expect(getStore().currentStep).toBe(0);
  });

  it("completeStep adds the step index to completedSteps", () => {
    act(() => useWizardStore.getState().completeStep(2));
    expect(getStore().completedSteps).toContain(2);
  });

  it("completeStep does not duplicate", () => {
    act(() => {
      useWizardStore.getState().completeStep(2);
      useWizardStore.getState().completeStep(2);
    });
    const count = getStore().completedSteps.filter((s) => s === 2).length;
    expect(count).toBe(1);
  });
});

describe("wizard store — route", () => {
  it("setRoute updates origin and destination", () => {
    act(() => useWizardStore.getState().setRoute("Mumbai", "Goa"));
    const s = getStore();
    expect(s.origin_city).toBe("Mumbai");
    expect(s.destination_city).toBe("Goa");
  });
});

describe("wizard store — dates", () => {
  it("setDates stores all date fields", () => {
    act(() =>
      useWizardStore.getState().setDates({
        departure_date: "2026-08-01",
        return_date: "2026-08-05",
        num_days: 4,
      })
    );
    const s = getStore();
    expect(s.departure_date).toBe("2026-08-01");
    expect(s.return_date).toBe("2026-08-05");
    expect(s.num_days).toBe(4);
  });

  it("accepts null for return_date", () => {
    act(() =>
      useWizardStore.getState().setDates({
        departure_date: "2026-08-01",
        return_date: null,
        num_days: 7,
      })
    );
    expect(getStore().return_date).toBeNull();
    expect(getStore().num_days).toBe(7);
  });
});

describe("wizard store — travelers", () => {
  it("setTravelers updates num_travelers", () => {
    act(() => useWizardStore.getState().setTravelers(4));
    expect(getStore().num_travelers).toBe(4);
  });
});

describe("wizard store — budget", () => {
  it("setBudget updates total_budget", () => {
    act(() => useWizardStore.getState().setBudget(75000));
    expect(getStore().total_budget).toBe(75000);
  });
});

describe("wizard store — preferences", () => {
  it("setTransportModes replaces modes", () => {
    act(() => useWizardStore.getState().setTransportModes(["flight", "bus"]));
    expect(getStore().preferences.transport_modes).toEqual(["flight", "bus"]);
  });

  it("toggleTransportMode adds when not present", () => {
    act(() => {
      useWizardStore.getState().setTransportModes(["train"]);
      useWizardStore.getState().toggleTransportMode("flight");
    });
    expect(getStore().preferences.transport_modes).toContain("flight");
    expect(getStore().preferences.transport_modes).toContain("train");
  });

  it("toggleTransportMode removes when already present", () => {
    act(() => {
      useWizardStore.getState().setTransportModes(["train", "flight"]);
      useWizardStore.getState().toggleTransportMode("train");
    });
    expect(getStore().preferences.transport_modes).not.toContain("train");
    expect(getStore().preferences.transport_modes).toContain("flight");
  });

  it("setAccommodationStyle updates the style", () => {
    act(() => useWizardStore.getState().setAccommodationStyle("luxury"));
    expect(getStore().preferences.accommodation_style).toBe("luxury");
  });

  it("setDietary updates dietary restrictions", () => {
    act(() => useWizardStore.getState().setDietary(["vegetarian", "gluten_free"]));
    expect(getStore().preferences.dietary).toEqual(["vegetarian", "gluten_free"]);
  });

  it("setInterests updates interests", () => {
    act(() => useWizardStore.getState().setInterests(["beach", "food"]));
    expect(getStore().preferences.interests).toEqual(["beach", "food"]);
  });

  it("setPace updates pace", () => {
    act(() => useWizardStore.getState().setPace("relaxed"));
    expect(getStore().preferences.pace).toBe("relaxed");
  });

  it("setSeatClass updates seat class", () => {
    act(() => useWizardStore.getState().setSeatClass("3A"));
    expect(getStore().preferences.preferred_seat_class).toBe("3A");
  });

  it("setSeatClass accepts null", () => {
    act(() => {
      useWizardStore.getState().setSeatClass("3A");
      useWizardStore.getState().setSeatClass(null);
    });
    expect(getStore().preferences.preferred_seat_class).toBeNull();
  });

  it("setMobilityNotes updates notes", () => {
    act(() => useWizardStore.getState().setMobilityNotes("Wheelchair required"));
    expect(getStore().preferences.mobility_notes).toBe("Wheelchair required");
  });
});

describe("wizard store — server handoff", () => {
  it("setCreatedTripId stores the trip ID", () => {
    act(() => useWizardStore.getState().setCreatedTripId("abc-123"));
    expect(getStore().createdTripId).toBe("abc-123");
  });

  it("setCreatedTripId accepts null (on error)", () => {
    act(() => {
      useWizardStore.getState().setCreatedTripId("abc-123");
      useWizardStore.getState().setCreatedTripId(null);
    });
    expect(getStore().createdTripId).toBeNull();
  });
});

describe("wizard store — reset", () => {
  it("reset clears all state back to defaults", () => {
    act(() => {
      useWizardStore.getState().setStep(4);
      useWizardStore.getState().setRoute("Delhi", "Manali");
      useWizardStore.getState().setBudget(100000);
      useWizardStore.getState().setCreatedTripId("xyz");
      useWizardStore.getState().reset();
    });
    const s = getStore();
    expect(s.currentStep).toBe(0);
    expect(s.origin_city).toBe("");
    expect(s.total_budget).toBe(25000);
    expect(s.createdTripId).toBeNull();
    expect(s.completedSteps).toEqual([]);
  });
});
