import type { TripSummary, TravelOption } from "@/lib/types";

export const landmarks = [
  ["Jaipur", "Hawa Mahal"],
  ["Goa", "Palolem Beach"],
  ["Mumbai", "Gateway of India"],
  ["Bengaluru", "Vidhana Soudha"],
  ["Udaipur", "Lake Pichola"],
  ["Delhi", "India Gate"],
];
export function destinations(
  t: Pick<TripSummary, "destination_city" | "additional_destinations">,
) {
  return [t.destination_city, ...(t.additional_destinations ?? [])].join(" → ");
}

const regions = {
  Maharashtra:
    "Mumbai|Mumbra|Navi Mumbai|Mumbai Suburban|Pune|Nashik|Lonavala|Nagpur|Mahabaleshwar|Chhatrapati Sambhajinagar|Thane",
  Karnataka:
    "Bengaluru|Mysuru|Hampi|Gokarna|Mangaluru|Coorg|Udupi|Hubballi|Chikmagalur|Badami|Belagavi",
  Goa: "Goa|Panaji|Madgaon|Mapusa|Calangute|Vasco da Gama",
  Rajasthan:
    "Jaipur|Udaipur|Jodhpur|Jaisalmer|Pushkar|Ajmer|Bikaner|Mount Abu|Kota|Sawai Madhopur",
  Delhi: "Delhi|New Delhi",
  Kerala:
    "Kochi|Munnar|Alappuzha|Thiruvananthapuram|Varkala|Wayanad|Kozhikode|Kumarakom",
  "Tamil Nadu":
    "Chennai|Ooty|Madurai|Coimbatore|Rameswaram|Kodaikanal|Kanyakumari",
  "Uttar Pradesh":
    "Agra|Lucknow|Varanasi|Ayodhya|Mathura|Vrindavan|Prayagraj|Noida",
  Gujarat: "Ahmedabad|Surat|Vadodara|Bhuj|Rajkot|Dwarka|Gandhinagar",
  "Himachal Pradesh": "Manali|Shimla|Dharamshala|Kasol|Kullu|Dalhousie",
  Uttarakhand: "Dehradun|Rishikesh|Haridwar|Nainital|Mussoorie|Auli",
  "West Bengal": "Kolkata|Darjeeling|Siliguri",
  "Madhya Pradesh": "Indore|Bhopal|Ujjain|Gwalior|Khajuraho",
  Punjab: "Amritsar|Ludhiana|Patiala",
  Telangana: "Hyderabad|Warangal",
  Odisha: "Puri|Bhubaneswar|Konark",
  "Andhra Pradesh": "Visakhapatnam|Tirupati|Vijayawada",
  India:
    "Chandigarh|Puducherry|Guwahati|Shillong|Patna|Srinagar|Jammu|Leh|Gangtok|Port Blair|Gurugram|Bodh Gaya|Raipur|Ranchi|Kohima|Imphal|Agartala",
};
const aliases: Record<string, string> = {
  bangalore: "Bengaluru",
  mysore: "Mysuru",
  bombay: "Mumbai",
  madras: "Chennai",
  calcutta: "Kolkata",
  cochin: "Kochi",
  mangalore: "Mangaluru",
  pondicherry: "Puducherry",
  panjim: "Panaji",
  margao: "Madgaon",
};
const cities = Object.entries(regions).flatMap(([region, list]) =>
  list.split("|").map((city) => ({ city, region })),
);
export function matches(value: string) {
  const q = value.trim().toLowerCase();
  if (!q) return [];
  return cities
    .map((item) => {
      const name = item.city.toLowerCase();
      const score = name.startsWith(q)
        ? 0
        : Object.entries(aliases).some(
              ([key, v]) => key.startsWith(q) && v === item.city,
            )
          ? 1
          : name.includes(q)
            ? 2
            : item.region.toLowerCase().startsWith(q)
              ? 3
              : 4;
      return { ...item, score };
    })
    .filter((v) => v.score < 4)
    .sort((a, b) => a.score - b.score)
    .slice(0, 7);
}
export function cityName(value: string) {
  const q = value.trim().replace(/\s+/g, " ").toLowerCase();
  return (aliases[q] ?? (q === "new delhi" ? "Delhi" : q)).toLowerCase();
}
export function needsCity(value: string) {
  const q = cityName(value);
  return (
    Object.keys(regions).some((r) => r.toLowerCase() === q) &&
    !cities.some((c) => c.city.toLowerCase() === q)
  );
}
export const minutes = (v: string) =>
  Number(v.slice(0, 2)) * 60 + Number(v.slice(3, 5));
export function rank(options: TravelOption[], preferred: string) {
  const gap = (o: TravelOption) =>
    Math.abs(minutes(o.departure) - minutes(preferred));
  const fastest = [...options].sort(
    (a, b) => a.duration - b.duration || gap(a) - gap(b),
  )[0];
  const closest = [...options].sort(
    (a, b) => gap(a) - gap(b) || a.duration - b.duration,
  )[0];
  return { fastest, closest };
}
