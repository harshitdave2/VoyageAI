"use client";
import { useEffect, useState } from "react";
import { useWizardStore } from "@/store";
import { matches, cityName, needsCity, landmarks } from "@/lib/route";
import type { WizardFieldErrors } from "@/hooks/useWizardSubmit";

function CityField({
  id,
  label,
  value,
  change,
  error,
}: {
  id: string;
  label: string;
  value: string;
  change: (city: string) => void;
  error?: string;
}) {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const choices = matches(value);
  const showing = open && choices.length > 0;
  function pick(city: string) {
    change(city);
    setOpen(false);
    setActive(-1);
  }
  return (
    <div className="city-field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        role="combobox"
        autoComplete="off"
        aria-autocomplete="list"
        aria-expanded={showing}
        aria-controls={showing ? id + "-list" : undefined}
        aria-activedescendant={
          showing && active >= 0 ? id + "-" + active : undefined
        }
        aria-invalid={!!error}
        value={value}
        placeholder={label === "From" ? "e.g. Mumbai" : "e.g. Goa"}
        maxLength={100}
        onFocus={() => setOpen(true)}
        onBlur={() => {
          setOpen(false);
          setActive(-1);
        }}
        onChange={(e) => {
          change(e.target.value);
          setOpen(true);
          setActive(-1);
        }}
        onKeyDown={(e) => {
          if (e.key === "Escape") setOpen(false);
          if (
            (e.key === "ArrowDown" || e.key === "ArrowUp") &&
            choices.length
          ) {
            e.preventDefault();
            setOpen(true);
            setActive(
              e.key === "ArrowDown"
                ? (active + 1) % choices.length
                : active <= 0
                  ? choices.length - 1
                  : active - 1,
            );
          }
          if (e.key === "Enter" && showing && choices[active]) {
            e.preventDefault();
            pick(choices[active].city);
          }
        }}
      />
      {showing && (
        <ul
          id={id + "-list"}
          role="listbox"
          aria-label={label + " suggestions"}
        >
          {choices.map(({ city, region }, i) => (
            <li
              role="option"
              key={city}
              aria-selected={i === active}
              id={id + "-" + i}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => pick(city)}
            >
              {city}
              <small>{region}</small>
            </li>
          ))}
        </ul>
      )}
      {error && (
        <p role="alert" className="text-sm text-amber-300">
          {error}
        </p>
      )}
    </div>
  );
}
export function WizardStep1Route({
  fieldErrors = {},
}: {
  fieldErrors?: WizardFieldErrors;
}) {
  const w = useWizardStore();
  const [checked, setChecked] = useState(false);
  const route = [
    w.origin_city,
    w.destination_city,
    ...w.additional_destinations,
  ];
  const set = (cities: string[]) =>
    w.setRoute(cities[0], cities[1], cities.slice(2));
  const change = (i: number, city: string) =>
    set(route.map((v, j) => (i === j ? city : v)));
  const { origin_city, destination_city, setRoute } = w;
  useEffect(() => {
    const place = new URLSearchParams(window.location.search).get("city");
    if (
      place &&
      landmarks.some(([city]) => city === place) &&
      !destination_city
    ) {
      setRoute(origin_city, place);
      window.history.replaceState(
        window.history.state,
        "",
        window.location.pathname,
      );
    }
  }, [origin_city, destination_city, setRoute]);
  function swap(i: number, j: number) {
    const next = route.slice();
    [next[i], next[j]] = [next[j], next[i]];
    set(next);
    if (w.stop_days.length) {
      const days = w.stop_days.slice();
      [days[i - 1], days[j - 1]] = [days[j - 1], days[i - 1]];
      w.setStopDays(days);
    }
  }
  const errors = route.map((v, i) =>
    v.trim().length < 2
      ? (i ? "Destination" : "Origin") + " city is required (min 2 characters)"
      : needsCity(v)
        ? "Pick a city in " + v.trim()
        : i && cityName(route[i - 1]) === cityName(v)
          ? "Consecutive stops cannot be the same city"
          : "",
  );
  return (
    <div className="flex flex-col gap-6">
      <header>
        <h2 className="text-2xl font-bold text-white">Where are you going?</h2>
        <p className="mt-2 text-sm text-slate-400">
          Build your route in travel order. Search by city or state, or enter a
          place yourself.
        </p>
      </header>
      <div className="route-fields">
        {route.map((v, i) => {
          const id =
            i === 0 ? "origin_city" : i === 1 ? "destination_city" : "city" + i;
          return (
            <div className="route-field" key={i}>
              <span>{i || "●"}</span>
              <CityField
                id={id}
                label={i === 0 ? "From" : i === 1 ? "To" : "Destination " + i}
                value={v}
                change={(city) => change(i, city)}
                error={(checked && errors[i]) || fieldErrors[id]}
              />
              {i > 0 && route.length > 2 && (
                <div className="city-controls">
                  <button
                    aria-label={"Move destination " + i + " up"}
                    disabled={i === 1}
                    onClick={() => swap(i, i - 1)}
                  >
                    ↑
                  </button>
                  <button
                    aria-label={"Move destination " + i + " down"}
                    disabled={i === route.length - 1}
                    onClick={() => swap(i, i + 1)}
                  >
                    ↓
                  </button>
                  <button
                    aria-label={"Remove destination " + i}
                    onClick={() => set(route.filter((_, j) => i !== j))}
                  >
                    ×
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>
      {fieldErrors.additional_destinations && (
        <p role="alert">{fieldErrors.additional_destinations}</p>
      )}
      {route.length < 11 && (
        <button
          className="add-city"
          onClick={() => {
            set([...route, ""]);
            requestAnimationFrame(() =>
              document.getElementById("city" + route.length)?.focus(),
            );
          }}
        >
          ＋ Add destination
        </button>
      )}
      <div>
        <p className="mb-3 text-xs uppercase tracking-widest text-slate-400">
          Popular destinations
        </p>
        <div className="flex flex-wrap gap-2">
          {[
            "Goa",
            "Manali",
            "Jaipur",
            "Udaipur",
            "Ooty",
            "Munnar",
            "Darjeeling",
          ].map((city) => (
            <button
              key={city}
              onClick={() => change(route.length - 1, city)}
              className="rounded-full border border-white/10 px-3 py-1.5 text-xs text-slate-300 hover:border-brand-400"
            >
              {city}
            </button>
          ))}
        </div>
      </div>
      <div className="flex justify-end">
        <button
          id="wizard-step1-next"
          className="btn btn-primary"
          onClick={() => {
            setChecked(true);
            if (!errors.some(Boolean)) {
              set(route.map((v) => v.trim()));
              w.nextStep();
            }
          }}
        >
          Continue — Dates →
        </button>
      </div>
    </div>
  );
}
