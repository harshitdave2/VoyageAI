"use client";
import { useState } from "react";
const centres: Record<string, number[]> = {
  jaipur: [26.9239, 75.8267],
  goa: [15.49, 73.83],
  delhi: [28.6139, 77.209],
  mumbai: [18.939, 72.835],
  munnar: [10.089, 77.06],
};
export const maps = (query: string) =>
  "https://www.google.com/maps/search/?api=1&query=" +
  encodeURIComponent(query);
export function LocalGuide({ city }: { city: string }) {
  const [point, setPoint] = useState<number[] | undefined>(
    centres[city.toLowerCase()],
  );
  const [weather, setWeather] = useState("");
  const [show, setShow] = useState(false);
  async function load() {
    setShow(true);
    setWeather("Checking local conditions…");
    try {
      let coords = point;
      if (!coords) {
        const search = await fetch(
          "https://geocoding-api.open-meteo.com/v1/search?count=10&countryCode=IN&name=" +
            encodeURIComponent(city),
          { signal: AbortSignal.timeout(8000) },
        );
        const place = (await search.json()).results?.find(
          (p: { country_code: string }) => p.country_code === "IN",
        );
        if (!place) throw Error();
        coords = [place.latitude, place.longitude];
        setPoint(coords);
      }
      const response = await fetch(
        "https://api.open-meteo.com/v1/forecast?latitude=" +
          coords[0] +
          "&longitude=" +
          coords[1] +
          "&timezone=Asia%2FKolkata&current=temperature_2m,precipitation,wind_speed_10m",
        { signal: AbortSignal.timeout(8000) },
      );
      const { current: c } = await response.json();
      setWeather(
        c.temperature_2m +
          "°C · " +
          c.precipitation +
          " mm precipitation · " +
          c.wind_speed_10m +
          " km/h wind · " +
          c.time.replace("T", " ") +
          " IST",
      );
    } catch {
      setWeather(
        "Weather unavailable. Check your connection or search the city in Maps.",
      );
    }
  }
  const [y, x] = point || [];
  return (
    <section className="panel">
      <div className="line">
        <h3>Explore {city}</h3>
        <button onClick={load}>
          {show ? "Refresh" : "Load map & weather"}
        </button>
      </div>
      <p>
        City centre · Current conditions via{" "}
        <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">
          Open-Meteo
        </a>{" "}
        and map via OpenStreetMap. Loading contacts these services.
      </p>
      <p role="status">{weather}</p>
      {show && point && (
        <iframe
          loading="lazy"
          title={"Map of " + city}
          className="w-full rounded-2xl"
          height="270"
          src={
            "https://www.openstreetmap.org/export/embed.html?bbox=" +
            [x - 0.047, y - 0.028, x + 0.047, y + 0.028].join(",") +
            "&layer=mapnik&marker=" +
            y +
            "," +
            x
          }
        />
      )}
      <div className="row">
        {["Attractions", "Cafés", "Rail stations", "Pharmacies"].map(
          (label) => (
            <a
              key={label}
              href={maps(label + " near " + city + ", India")}
              target="_blank"
              rel="noreferrer"
            >
              {label} ↗
            </a>
          ),
        )}
      </div>
    </section>
  );
}
