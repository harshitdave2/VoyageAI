"use client";
import { useEffect, useState, useRef } from "react";
import { useParams } from "next/navigation";
import {RouteGuide} from "@/components/itinerary/RouteGuide";
import {destinations} from "@/lib/route";
import Link from "next/link";
import { apiGet, apiPut } from "@/lib/api";
import type { TripResponse, ItineraryDetailResponse } from "@/lib/types";
import { LocalGuide, maps } from "@/components/companion/LocalGuide";
import {
  type Book,
  type Journey,
  type Companion,
  type Stop,
  cost,
  offline,
  originals,
  reschedule,
  schedule,
  split,
  toggle,
  tripDay,
  minute,
} from "@/components/companion/journey";

const tabs = ["Prepare", "On the go", "Replan", "Journal"];
const kit = [
  "Photo ID",
  "Tickets & reservations",
  "Payment cards",
  "Medicines",
  "Charger",
  "Water bottle",
  "Rain layer",
  "Offline itinerary",
];
const paise = (value: unknown) => Math.round(Number(value) * 100);
const sum = (items: { paise: number }[]) =>
  items.reduce((n, e) => n + e.paise, 0);
export default function CompanionPage() {
  const { tripId } = useParams<{ tripId: string }>();
  return <Notebook key={tripId} id={tripId} />;
}
function Notebook({ id }: { id: string }) {
  const path = "/trips/" + id;
  const [data, setData] = useState<Journey>();
  const [tab, setTab] = useState(0);
  const [day, setDay] = useState(1);
  const [edit, setEdit] = useState<Stop>();
  const [busy, setBusy] = useState(false);
  const lock = useRef(false);
  const [error, setError] = useState("");
  const [delay, setDelay] = useState(30);
  useEffect(() => {
    let cancelled = false;
    async function load() {
      const [trip, extra] = await Promise.all([
        apiGet<TripResponse>(path),
        apiGet<Companion>(path + "/companion"),
      ]);
      const days = trip.itinerary_id
        ? (
            await apiGet<ItineraryDetailResponse>(
              "/itinerary/" + trip.itinerary_id,
            )
          ).day_plans
        : [];
      if (cancelled) return;
      const today = new Intl.DateTimeFormat("sv-SE", {
        timeZone: "Asia/Kolkata",
      }).format(new Date());
      setDay(tripDay(trip.departure_date, today, trip.num_days));
      setTab(
        today < trip.departure_date
          ? 0
          : Date.parse(today) - Date.parse(trip.departure_date) >=
              trip.num_days * 86400000
            ? 3
            : 1,
      );
      setData({ ...extra, trip, days });
    }
    load().catch(() => {
      if (!cancelled)
        setError(
          "Cannot open this trip. Check your connection and make sure the database migration has run.",
        );
    });
    return () => {
      cancelled = true;
    };
  }, [path]);
  if (!data)
    return (
      <p role="status">
        {error || "Opening your companion…"}{" "}
        {error && <Link href="/dashboard">My trips</Link>}
      </p>
    );
  const { book: b, trip: t, days, hotels, routes } = data;
  const leg = t.legs?.find(l=>l.start<=day && day<l.start+l.days);
  const multi = (t.legs?.length??0)>1;
  const city = leg?.city ?? t.destination_city;
  const places = multi ? (leg?.sights ?? []).map(name=>({name,minutes:90,price:0,detail:"Suggested visit"})) : data.places;
  const base = originals(days);
  const stops = schedule(base, b.changes);
  const current = stops.filter((s) => s.day === day);
  const next = current.find((s) => !b.visited.includes(s.key));
  const spent = sum(b.expenses);
  const limit = paise(t.total_budget);
  const date = new Date(
    Date.parse(t.departure_date) + (day - 1) * 86400000,
  ).toLocaleDateString("en-IN", {
    weekday: "short",
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
  const numbers = (n: number) => Array.from({ length: n }, (_, i) => i + 1);
  const shifted = reschedule(stops, day, delay, b.visited);
  const delta = sum(stops) - sum(base);
  const room = hotels.find((h) => h.name === b.hotel);
  const fare = routes.find((r) => r.name === b.route);
  const estimate =
    paise(fare?.price || 0) +
    paise(room?.price || 0) * (t.num_days - 1) +
    sum(stops);
  async function update(patch: Partial<Book>) {
    if (lock.current) return false;
    lock.current = true;
    setBusy(true);
    setError("");
    try {
      const book = await apiPut<Book>(path + "/companion", { ...b, ...patch });
      setData((prev) => prev && { ...prev, book });
      return true;
    } catch (e) {
      setError(
        (e as { status?: number }).status === 409
          ? "Another tab saved changes. Reload before continuing."
          : "Could not save. Check the entry and connection, then retry.",
      );
      return false;
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  function revise(items: Stop[]) {
    return update({
      changes: [
        ...b.changes.filter((c) => !items.some((i) => i.key === c.key)),
        ...items,
      ],
    });
  }
  function add(title = "", minutes = 45, price = 0) {
    setEdit({
      key: "new-" + Date.now(),
      title,
      day,
      time: "10:00",
      minutes,
      paise: price,
    });
    setTab(2);
  }
  function download() {
    const url = URL.createObjectURL(
      new Blob([offline(data!)], { type: "text/plain;charset=utf-8" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "Voyage-" + city + ".txt";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  const conflicts =
    edit &&
    stops.filter(
      (s) =>
        s.day === edit.day &&
        s.key !== edit.key &&
        minute(s.time) < minute(edit.time) + edit.minutes &&
        minute(edit.time) < minute(s.time) + s.minutes,
    );
  const balances = split(b.expenses, t.num_travelers);
  return (
    <div className="journey">
      <div className="line">
        <Link href={path}>← Trip overview</Link>
        <button onClick={download}>Download offline copy ↓</button>
      </div>
      <header className="panorama">
        <small>VOYAGE / TRIP COMPANION</small>
        <h1>{city}</h1>
        <p>
          {t.origin_city} → {destinations(t)} · {t.num_days} days · {t.num_travelers}{" "}
          travellers
        </p>
        {t.itinerary_id && (
          <Link href={path + "/itinerary/" + t.itinerary_id}>
            Original itinerary ↗
          </Link>
        )}
      </header>
      <div className="metrics">
        {[
          [
            "Stops visited",
            b.visited.filter((k) => stops.some((s) => s.key === k)).length +
              " / " +
              stops.length,
          ],
          ["Spent", cost(spent)],
          ["Remaining", cost(limit - spent)],
          ["Memories", b.memories.length],
        ].map(([name, value]) => (
          <div key={name}>
            <small>{name}</small>
            <strong>{value}</strong>
          </div>
        ))}
      </div>
      <nav aria-label="Trip tools">
        {tabs.map((name, i) => (
          <button
            key={name}
            aria-pressed={tab === i}
            onClick={() => {
              setTab(i);
              setEdit(undefined);
            }}
          >
            {name}
          </button>
        ))}
      </nav>
      <div className="line">
        <label>
          Travel day{" "}
          <select
            value={day}
            onChange={(e) => {
              setDay(+e.target.value);
              setEdit(undefined);
            }}
          >
            {numbers(t.num_days).map((n) => (
              <option value={n} key={n}>
                Day {n}{multi ? " · "+ t.legs?.find(l=>l.start<=n&&n<l.start+l.days)?.city : ""}
              </option>
            ))}
          </select>{" "}
          · {date}
        </label>
        <span className="sync" role="status">
          {busy ? "Saving…" : error ? "Unsaved" : "Synced · v" + b.revision}
        </span>
      </div>
      {error && (
        <p className="warn" role="alert">
          {error} <button onClick={() => location.reload()}>Reload</button>
        </p>
      )}
      <fieldset disabled={busy} className="min-w-0">
        {tab === 0 && (
          <>
            <div className="panel">
              <h2>Pack for {city}</h2>
              <p>
                {b.packed.length} of {kit.length} essentials ready
              </p>
              <div className="pack">
                {kit.map((k) => (
                  <label key={k}>
                    <input
                      type="checkbox"
                      checked={b.packed.includes(k)}
                      onChange={() => update({ packed: toggle(b.packed, k) })}
                    />{" "}
                    {k}
                  </label>
                ))}
              </div>
            </div>
            {multi ? <RouteGuide trip={t} activeDay={day} /> : <>
            <section className="panel">
              <small>SHORTLIST ESTIMATE</small>
              <h2>
                {cost(estimate)} of {cost(limit)}
              </h2>
              <p>
                Includes selected outbound transport, one room for{" "}
                {t.num_days - 1} nights and scheduled activities. Check for
                overlapping charges. Catalogue estimates in INR, no bookings.
              </p>
              <progress value={Math.min(estimate, limit)} max={limit} />
              {estimate > limit && (
                <p className="warn">
                  Over by {cost(estimate - limit)}. Choose a cheaper option or
                  revise your stops.
                </p>
              )}
            </section>
            <div className="pair">
              {(["route", "hotel"] as const).map((kind) => (
                <section className="panel" key={kind}>
                  <h3>
                    {kind === "route" ? "Getting there" : "Where to stay"}
                  </h3>
                  <p>
                    {kind === "route"
                      ? "Group fare · one way"
                      : "One room · per night"}{" "}
                    · Tap to shortlist
                  </p>
                  {(kind === "route" ? routes : hotels).map((c, i) => (
                    <button
                      key={i}
                      className="choice"
                      aria-pressed={b[kind] === c.name}
                      onClick={() =>
                        update({ [kind]: b[kind] === c.name ? null : c.name })
                      }
                    >
                      <span>
                        {c.name}
                        <small>{c.detail}</small>
                      </span>
                      {cost(paise(c.price))}
                    </button>
                  ))}
                  {!(kind === "route" ? routes : hotels).length && (
                    <a
                      href={maps(
                        kind === "route"
                          ? t.origin_city + " to " + city
                          : "Hotels in " + city,
                      )}
                      target="_blank"
                      rel="noreferrer"
                    >
                      No catalogue matches · Search Maps ↗
                    </a>
                  )}
                </section>
              ))}
            </div>
            </>}
          </>
        )}
        {tab === 1 && (
          <>
            <section className="panel">
              <small>UP NEXT · DAY {day}</small>
              <h2>
                {next
                  ? next.time + " · " + next.title
                  : current.length
                    ? "Day complete"
                    : "A free day"}
              </h2>
              {next && (
                <a
                  href={
                    "https://www.google.com/maps/dir/?api=1&destination=" +
                    encodeURIComponent(next.title + ", " + city + ", India")
                  }
                  target="_blank"
                  rel="noreferrer"
                >
                  Get directions ↗
                </a>
              )}
            </section>
            <LocalGuide key={city} city={city} />
          </>
        )}
        {tab === 2 && (
          <section className="panel">
            <h2>Change of plans?</h2>
            <p>
              Shift unfinished stops, resolve overlaps and leave completed stops
              in place. Changes apply to this companion only.
            </p>
            <div className="row">
              <select
                aria-label="Schedule adjustment"
                value={delay}
                onChange={(e) => setDelay(+e.target.value)}
              >
                {[-60, -30, 0, 30, 60, 120].map((n) => (
                  <option key={n} value={n}>
                    {n === 0
                      ? "Fix overlaps"
                      : (n > 0 ? "+" : "") + n + " minutes"}
                  </option>
                ))}
              </select>
              <button
                disabled={!shifted?.length || !!edit}
                onClick={() => shifted && revise(shifted)}
              >
                Apply to day {day}
              </button>
            </div>
            <p>
              {shifted
                ? shifted.map((s) => s.time + " " + s.title).join("  ·  ") ||
                  "No unfinished stops"
                : "Cannot fit around visited stops or midnight. Move a stop to another day."}
            </p>
            <p>
              Activity cost change from original · {delta > 0 ? "+" : ""}
              {cost(delta)}
            </p>
          </section>
        )}
        {tab === 2 && edit && (
          <form
            className="panel"
            onSubmit={async (e) => {
              e.preventDefault();
              if (await revise([edit])) {
                setDay(edit.day);
                setEdit(undefined);
              }
            }}
          >
            <h3>Stop details</h3>
            <label>
              Place or activity
              <input
                required
                maxLength={250}
                value={edit.title}
                onChange={(e) => setEdit({ ...edit, title: e.target.value })}
              />
            </label>
            <div className="pair">
              <label>
                Day
                <select
                  value={edit.day}
                  onChange={(e) => setEdit({ ...edit, day: +e.target.value })}
                >
                  {numbers(t.num_days).map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
              </label>
              <label>
                Time
                <input
                  type="time"
                  required
                  value={edit.time}
                  onChange={(e) => setEdit({ ...edit, time: e.target.value })}
                />
              </label>
              <label>
                Minutes
                <input
                  type="number"
                  min={1}
                  max={1440}
                  required
                  value={edit.minutes || ""}
                  onChange={(e) =>
                    setEdit({ ...edit, minutes: +e.target.value })
                  }
                />
              </label>
              <label>
                Group cost ₹
                <input
                  type="number"
                  min="0"
                  step=".01"
                  required
                  defaultValue={edit.paise / 100}
                  key={edit.key}
                  onChange={(e) =>
                    setEdit({ ...edit, paise: paise(e.target.value) })
                  }
                />
              </label>
            </div>
            {conflicts?.length ? (
              <p className="warn">
                Overlaps {conflicts[0].title}. Choose another time.
              </p>
            ) : null}
            {minute(edit.time) + edit.minutes > 1440 && (
              <p className="warn">Ends after midnight.</p>
            )}
            <div className="row">
              <button
                className="primary"
                disabled={
                  !edit.title.trim() ||
                  !!conflicts?.length ||
                  minute(edit.time) + edit.minutes > 1440
                }
              >
                Save stop
              </button>
              <button type="button" onClick={() => setEdit(undefined)}>
                Cancel
              </button>
            </div>
          </form>
        )}
        {(tab === 1 || tab === 2) && (
          <>
            <section className="panel">
              <div className="line">
                <h3>
                  Day {day} · {cost(sum(current))}
                </h3>
                <button disabled={!!edit} onClick={() => add()}>
                  ＋ Add stop
                </button>
              </div>
              {current.map((s) => (
                <div className="line stop" key={s.key}>
                  <div>
                    <small>
                      {s.time} · {s.minutes} MIN · {cost(s.paise)}
                    </small>
                    <a
                      href={maps(s.title + ", " + city)}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {s.title} ↗
                    </a>
                  </div>
                  <div className="row">
                    {tab === 1 ? (
                      <button
                        aria-pressed={b.visited.includes(s.key)}
                        onClick={() =>
                          update({ visited: toggle(b.visited, s.key) })
                        }
                      >
                        {b.visited.includes(s.key)
                          ? "✓ Visited"
                          : "Mark visited"}
                      </button>
                    ) : b.visited.includes(s.key) ? (
                      <span>Visited</span>
                    ) : (
                      <>
                        <button disabled={!!edit} onClick={() => setEdit(s)}>
                          Edit
                        </button>
                        {b.changes.some((c) => c.key === s.key) && (
                          <button
                            disabled={!!edit}
                            onClick={() =>
                              update({
                                changes: b.changes.filter(
                                  (c) => c.key !== s.key,
                                ),
                              })
                            }
                          >
                            {base.some((c) => c.key === s.key)
                              ? "Restore"
                              : "Remove"}
                          </button>
                        )}
                      </>
                    )}
                  </div>
                </div>
              ))}
              {!current.length && <p>Add a stop below or create your own.</p>}
            </section>
            <section className="panel">
              <h3>Discover {city}</h3>
              <p>{multi?"Allow 90 minutes and check entry fees directly.":"Catalogue suggestions · Entry estimate for your group"}</p>
              {places.length === 0 && (
                <a
                  href={maps("Things to do in " + city)}
                  target="_blank"
                  rel="noreferrer"
                >
                  Find local attractions ↗
                </a>
              )}
              {places
                .slice()
                .sort((a, b) => +a.price - +b.price)
                .map((place) => (
                  <div className="line stop" key={place.name}>
                    <div>
                      <small>
                        {place.detail} · {place.minutes} MIN
                      </small>
                      <a
                        href={maps(place.name + " " + city)}
                        target="_blank"
                        rel="noreferrer"
                      >
                        {place.name} ↗
                      </a>
                    </div>
                    <button
                      disabled={!!edit}
                      onClick={() =>
                        add(
                          place.name,
                          place.minutes,
                          paise(place.price) * t.num_travelers,
                        )
                      }
                    >
                      ＋ {multi ? "Add" : cost(paise(place.price) * t.num_travelers)}
                    </button>
                  </div>
                ))}
            </section>
          </>
        )}
        {tab === 3 && (
          <>
            <div className="pair">
              <form
                className="panel"
                onSubmit={async (e) => {
                  e.preventDefault();
                  const form = e.currentTarget;
                  const fields = new FormData(form);
                  const expense = {
                    label: String(fields.get("label")),
                    category: String(fields.get("category")),
                    payer: Number(fields.get("payer")),
                    paise: paise(fields.get("amount")),
                    day,
                  };
                  if (await update({ expenses: [expense, ...b.expenses] }))
                    form.reset();
                }}
              >
                <h3>Log an expense</h3>
                <label>
                  Description
                  <input
                    name="label"
                    required
                    maxLength={150}
                    placeholder="Dinner at the market"
                  />
                </label>
                <label>
                  Amount ₹
                  <input
                    type="number"
                    name="amount"
                    step=".01"
                    min=".01"
                    required
                  />
                </label>
                <div className="pair">
                  <label>
                    Category
                    <select name="category">
                      {["Food", "Transit", "Stay", "Tickets", "Other"].map(
                        (c) => (
                          <option key={c}>{c}</option>
                        ),
                      )}
                    </select>
                  </label>
                  <label>
                    Paid by
                    <select name="payer">
                      {numbers(t.num_travelers).map((n) => (
                        <option key={n} value={n}>
                          Traveller {n}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                <button className="primary">Save expense</button>
              </form>
              <form
                className="panel"
                onSubmit={async (e) => {
                  e.preventDefault();
                  const form = e.currentTarget;
                  const text = String(new FormData(form).get("memory")).trim();
                  if (
                    text &&
                    (await update({ memories: [{ day, text }, ...b.memories] }))
                  )
                    form.reset();
                }}
              >
                <h3>Day {day} · Field notes</h3>
                <label>
                  What will you remember?
                  <textarea
                    name="memory"
                    required
                    maxLength={1200}
                    rows={6}
                    placeholder="A sound, a flavour, someone you met…"
                  />
                </label>
                <button className="primary">Save memory</button>
              </form>
            </div>
            <section className="panel">
              <h3>Split evenly · {cost(spent)}</h3>
              <p>
                {spent > limit
                  ? "Over budget by " + cost(spent - limit)
                  : cost(limit - spent) + " left"}{" "}
                · Entire trip
              </p>
              {balances.map((n, i) => (
                <div className="line" key={i}>
                  Traveller {i + 1}
                  <strong>
                    {n > 0 ? "Gets back " : n < 0 ? "Owes " : "Settled "}
                    {cost(Math.abs(n))}
                  </strong>
                </div>
              ))}
              {b.expenses.map((e, i) => (
                <div className="line stop" key={i}>
                  <div>
                    <small>
                      DAY {e.day} · {e.category} · TRAVELLER {e.payer}
                    </small>
                    {e.label} · {cost(e.paise)}
                  </div>
                  <button
                    onClick={() =>
                      confirm("Delete expense?") &&
                      update({ expenses: b.expenses.filter((_, k) => k !== i) })
                    }
                  >
                    Delete
                  </button>
                </div>
              ))}
            </section>
            {b.memories.map((m, i) => (
              <article className="panel" key={i}>
                <small>
                  {city} · DAY {m.day}
                </small>
                <p className="whitespace-pre-wrap">{m.text}</p>
                <button
                  onClick={() =>
                    confirm("Delete memory?") &&
                    update({ memories: b.memories.filter((_, k) => k !== i) })
                  }
                >
                  Delete
                </button>
              </article>
            ))}
          </>
        )}
      </fieldset>
    </div>
  );
}
