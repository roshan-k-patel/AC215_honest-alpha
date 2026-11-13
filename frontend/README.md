# React examples of the console

Three examples of the console's Home and Benchmark screens, built with React, Tailwind and Motion. They read the same
API as the console and are served by the API at `/static/app/`.

- `npm install` once.
- `npm run dev` starts a development server on port 5173. It sends API requests to the local API on port 8000, so start
  the stack first. Open `http://127.0.0.1:5173/static/app/`.
- `npm run build` writes the built files to `src/api/api/static/app/`. Rebuild the API container to serve them.

The components in `src/components/ui/` follow the pattern of shadcn/ui: Radix primitives, class-variance-authority and
Tailwind, with colour tokens under the same names. Each example sets its own tokens in `src/index.css`.
