"use client";
import { useState } from "react";
import type { TripResponse, JourneyLeg, TravelOption } from "@/lib/types";
import { landmarks, minutes, rank } from "@/lib/route";

const maps = (q: string) =>
  "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(q);
const duration = (m: number) =>
  [m >= 60 ? Math.floor(m / 60) + "h" : "", m % 60 ? (m % 60) + "m" : ""]
    .filter(Boolean)
    .join(" ");
function time(m: number) {
  return (
    String(Math.floor(m / 60) % 24).padStart(2, "0") +
    ":" +
    String(m % 60).padStart(2, "0") +
    (m >= 1440 ? " +" + Math.floor(m / 1440) + "d" : "")
  );
}
function Compare({
  leg,
  mode,
  preferred,
}: {
  leg: JourneyLeg;
  mode: string;
  preferred: string;
}) {
  const [extra, setExtra] = useState<TravelOption[]>([]);
  const options = [...leg.options.filter((o) => o.mode === mode), ...extra];
  const { fastest, closest } = rank(options, preferred);
  const rail = mode === "train";
  const transport = rail || mode === "flight";
  const query = leg.origin + " to " + leg.city + " " + leg.date;
  const search = rail
    ? "https://www.irctc.co.in/nget/train-search"
    : mode === "flight"
      ? "https://www.google.com/travel/flights?q=" + encodeURIComponent(query)
      : "https://www.google.com/maps/dir/?api=1&origin=" +
        encodeURIComponent(leg.origin) +
        "&destination=" +
        encodeURIComponent(leg.city);
  return (
    <section className="mode-box">
      <div className="guide-row">
        <h4>{mode}</h4>
        <a href={search} target="_blank" rel="noreferrer">
          {rail
            ? "Check IRCTC"
            : mode === "flight"
              ? "Check flights"
              : "Directions"}{" "}
          ↗
        </a>
      </div>
      {options.length > 0 ? (
        <div className="service-grid">
          {options
            .slice()
            .sort((a, b) => a.duration - b.duration)
            .map((o, i) => (
              <div key={i} className="service">
                <div className="guide-row">
                  <b>
                    {o.departure} → {time(minutes(o.departure) + o.duration)}
                  </b>
                  <span>{duration(o.duration)}</span>
                </div>
                <p>{o.name}</p>
                {minutes(o.departure) + o.duration >= leg.days * 1440 && (
                  <p className="caution">
                    Arrives after your time in {leg.city}. Extend this stop.
                  </p>
                )}
                <div className="badges">
                  {o === fastest && <span>Fastest listed</span>}
                  {o === closest && <span>Closest to {preferred}</span>}
                  {extra.includes(o) && (
                    <button
                      onClick={() => setExtra(extra.filter((x) => x !== o))}
                    >
                      Remove
                    </button>
                  )}
                </div>
              </div>
            ))}
        </div>
      ) : (
        <p>
          {leg.estimates[mode] ? (
            <>
              Allow roughly <strong>{duration(leg.estimates[mode])}</strong> in
              transit.{" "}
            </>
          ) : null}
          {transport
            ? "No matching timetable here. Check whether a direct service runs."
            : mode === "bus" || mode === "car"
              ? "Check the route and add rest stops."
              : "Use this for local journeys. Check an intercity connection too."}
        </p>
      )}
      {rail &&
        leg.notices.map((n) => (
          <p key={n} className="caution">
            Excluded for this date · {n}
          </p>
        ))}
      {transport && (
        <details>
          <summary>Compare another {mode}</summary>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              const name = String(f.get("name")).trim();
              if (!name) return;
              setExtra([
                ...extra,
                {
                  name,
                  mode,
                  departure: String(f.get("depart")),
                  duration: Number(f.get("duration")),
                },
              ]);
              e.currentTarget.reset();
            }}
          >
            <label>
              Service
              <input
                name="name"
                required
                pattern=".*\S.*"
                maxLength={80}
                placeholder={rail ? "Train number" : "Flight number"}
              />
            </label>
            <label>
              Departs
              <input
                name="depart"
                type="time"
                required
                defaultValue={preferred}
              />
            </label>
            <label>
              Minutes
              <input
                name="duration"
                type="number"
                required
                min={1}
                max={4320}
              />
            </label>
            <button type="submit">Compare</button>
          </form>
          <p>
            Use the same departure date. Your additions stay in this view only
            and leave the itinerary unchanged.
          </p>
        </details>
      )}
    </section>
  );
}
function Places({
  title,
  city,
  items,
  search,
  children,
}: {
  title: string;
  city: string;
  items: string[];
  search: string;
  children: React.ReactNode;
}) {
  return (
    <section>
      <h4>{title}</h4>
      {children}
      {items.map((item) => (
        <a
          className="place-link"
          key={item}
          href={maps(item + ", " + city)}
          target="_blank"
          rel="noreferrer"
        >
          {item} ↗
        </a>
      ))}
      <a
        className="place-link"
        href={maps(search + " in " + city)}
        target="_blank"
        rel="noreferrer"
      >
        Find {search} ↗
      </a>
    </section>
  );
}
export function RouteGuide({
  trip,
  activeDay,
}: {
  trip: TripResponse;
  activeDay?: number;
}) {
  const [index, setIndex] = useState(0);
  const [times, setTimes] = useState<Record<number, string>>({});
  const legs = trip.legs ?? [];
  const leg = activeDay
    ? legs.find((l) => l.start <= activeDay && activeDay < l.start + l.days)
    : legs[index];
  if (!leg) return null;
  const preferred = times[leg.start] || trip.preferred_departure || "08:00";
  const prefs = trip.preferences;
  const food = prefs.dietary
    ?.filter((x) => String(x) !== "none")
    .join(", ")
    .replaceAll("_", " ");
  const photo = landmarks.find(([name]) => name === leg.city);
  return (
    <section className="route-guide" aria-label="Journey guide">
      <div className="guide-row">
        <h2>Journey guide</h2>
        <small>
          {legs.length} {legs.length === 1 ? "stop" : "stops"} · IST
        </small>
      </div>
      {!activeDay && legs.length > 1 && (
        <div className="leg-tabs">
          {legs.map((l, i) => (
            <button
              key={i}
              onClick={() => setIndex(i)}
              aria-pressed={index === i}
            >
              {i + 1} · {l.city}
            </button>
          ))}
        </div>
      )}
      <div
        className="leg-head"
        style={
          photo
            ? {
                backgroundImage:
                  "linear-gradient(95deg,#092433 12%,#092433d9 49%,#09243324),url(/cities/" +
                  leg.city.toLowerCase() +
                  ".webp)",
              }
            : undefined
        }
      >
        <small>
          Day {leg.start}
          {leg.days > 1 ? " – " + (leg.start + leg.days - 1) : ""} &nbsp; /
          &nbsp;{" "}
          {new Date(leg.date + "T12:00:00").toLocaleDateString("en-IN", {
            weekday: "short",
            day: "numeric",
            month: "short",
            year: "numeric",
          })}
        </small>
        <h3>
          {leg.origin} → {leg.city}
        </h3>
        <p>
          {leg.km != null
            ? "≈ " + leg.km.toLocaleString("en-IN") + " km straight line"
            : "Distance unavailable"}{" "}
          ·{" "}
          <a
            href={
              "https://www.google.com/maps/dir/?api=1&origin=" +
              encodeURIComponent(leg.origin) +
              "&destination=" +
              encodeURIComponent(leg.city)
            }
            target="_blank"
            rel="noreferrer"
          >
            See route ↗
          </a>
        </p>
      </div>
      {leg.arrival != null && (
        <p
          className={leg.arrival >= leg.days * 1440 ? "caution" : "leg-advice"}
        >
          {leg.service
            ? "Quickest listed connection · " + leg.service
            : "Estimated transit"}{" "}
          · arrive around {time(leg.arrival)} before local transfers.{" "}
          {leg.arrival >= leg.days * 1440
            ? "This crosses into your next stop or past the trip. Add a day or choose a faster mode."
            : leg.arrival % 1440 >= 1200
              ? "Arrange late check-in."
              : "Leave a buffer before your first reservation."}
        </p>
      )}
      <p>
        Reference schedules and estimates only. Confirm dates, fares and
        availability before booking. Comparisons use the same departure date.
      </p>
      {prefs.transport_modes.some((m) => m === "train" || m === "flight") && (
        <div className="guide-row mb-4">
          <label className="flex items-center gap-3 text-sm">
            Compare departures near
            <input
              className="rounded-lg border border-white/20 bg-surface-800 px-2 py-1"
              type="time"
              value={preferred}
              onChange={(event) =>
                setTimes({ ...times, [leg.start]: event.target.value })
              }
            />
          </label>
          <span className="text-xs text-slate-400">
            Preview only · saved days stay the same
          </span>
        </div>
      )}
      {prefs.transport_modes.map((mode) => (
        <Compare
          key={mode + "-" + leg.start}
          leg={leg}
          mode={mode}
          preferred={preferred}
        />
      ))}
      <div className="place-grid">
        <Places
          title={"Stay · " + leg.area}
          city={leg.city}
          items={leg.hotels}
          search={prefs.accommodation_style === "hostel" ? "hostels" : "hotels"}
        >
          <p>
            {leg.room}.{" "}
            {trip.num_days > 1 && (
              <>
                Target ₹{leg.room_target.toLocaleString("en-IN")} per{" "}
                {prefs.accommodation_style === "hostel" ? "bed" : "room"} per
                night using 35% of your budget. Check current rates.
              </>
            )}
          </p>
        </Places>
        <Places
          title="Where to eat"
          city={leg.city}
          items={leg.food}
          search={(food ? food + " " : "") + "restaurants"}
        >
          <p>
            {food
              ? "Ask about " + food + " options before ordering."
              : "Check opening hours and reserve ahead for dinner."}
          </p>
        </Places>
        <Places
          title="Explore"
          city={leg.city}
          items={leg.sights.slice(0, 3)}
          search="attractions"
        >
          <p>{leg.tip}</p>
        </Places>
      </div>
    </section>
  );
}
