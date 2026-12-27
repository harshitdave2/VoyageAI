import Link from "next/link";
const phases = [
  [
    "Prepare",
    "Compare stays and fares, set your budget and pack the essentials.",
  ],
  [
    "Explore",
    "Open your daily route, check local weather and find stops nearby.",
  ],
  [
    "Adapt",
    "Delay a busy afternoon or swap a stop without losing your original plan.",
  ],
  [
    "Remember",
    "Split expenses, keep field notes and take an offline copy home.",
  ],
];
export default function LandingPage() {
  return (
    <main className="voyage-home">
      <header>
        <Link className="wordmark" href="/">
          ◈ Voyage<span>AI</span>
        </Link>
        <nav>
          <a href="#journey">How it works</a>
          <Link href="/login">Sign in</Link>
          <Link className="coral" href="/register">
            Get started ↗
          </Link>
        </nav>
      </header>
      <section className="panorama">
        <small>01 / INDIA &nbsp; · &nbsp; TRAVEL COMPANION</small>
        <h1>
          Follow your
          <br />
          <em>curiosity.</em>
        </h1>
        <p>
          From the first train to the last sunset. Plan your days with AI and
          keep your route, costs and memories together.
        </p>
        <Link className="coral" href="/register">
          Plan my trip &nbsp; →
        </Link>
        <div className="ticket">
          <small>SAMPLE JOURNEY &nbsp; / &nbsp; 03 DAYS</small>
          <strong>Delhi → Jaipur</strong>
          <span>2 travellers &nbsp; · &nbsp; ₹30,000 budget</span>
        </div>
      </section>
      <section id="journey">
        <h2>One trip, four chapters.</h2>
        <div className="chapters">
          {phases.map(([title, desc], i) => (
            <article key={title}>
              <small>0{i + 1}</small>
              <h3>{title}</h3>
              <p>{desc}</p>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
