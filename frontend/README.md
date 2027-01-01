# Learning Agent frontend

The frontend is a Next.js app for notebook-scoped chat and PDF-assisted
learning.

## Screenshots

![Learning Agent home screen](../docs/home.png)

![Learning Agent chat screen](../docs/chat.png)

## Setup

### Prerequisites

- Git
- Node.js 20.9 or newer and npm
- The Learning Agent backend and its local services; see the
  [project setup guide](../README.md#project-setup)

Clone the repository and install the frontend dependencies:

```bash
git clone https://github.com/Aryan6600/Thinker.git
cd Thinker/frontend
npm ci
```

The frontend expects the backend at `http://127.0.0.1:8000` by default. To use
a different backend address, create `frontend/.env.local`:

```dotenv
NEXT_PUBLIC_FASTAPI_URL=http://127.0.0.1:8000
```

Restart the frontend development server after changing this setting.

## Run locally

Start the backend and its required services by following the
[project setup guide](../README.md#project-setup). Then, from the `frontend`
directory, run:

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

Other useful commands:

```bash
npm run lint
npm run build
npm run start
```

- `npm run lint` runs ESLint against the frontend source to report lint issues.
- `npm run build` creates an optimized production build and reports build-time
  or TypeScript errors. Run this before `npm run start`.
- `npm run start` serves the production build locally; it requires a successful
  `npm run build` first. Use `npm run dev` while developing instead.
