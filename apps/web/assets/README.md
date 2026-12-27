# assets/

Static assets for the VoyageAI web application.

## Structure

```
assets/
├── icons/      — SVG icons (not from an icon library)
├── images/     — Static images (OG images, favicons, etc.)
└── fonts/      — Self-hosted fonts (if needed beyond Google Fonts)
```

## Guidelines

- Icons from icon libraries (e.g., Heroicons, Lucide) are imported via npm — they do not live here.
- Application images that need to be served via Next.js `<Image>` go in `public/` at the project root.
- This directory is for build-time assets imported directly in TypeScript/CSS files.

## Phase 9C

The design system (Phase 9C) will populate:
- `icons/` — custom brand icons
- `images/` — VoyageAI logo variants
