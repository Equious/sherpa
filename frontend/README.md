# Conversational Filter - Frontend

React + TypeScript frontend for the AI-powered conversational data filtering system.

## Features

- **Chat Interface**: Conversational AI that guides the filtering process
- **Real-time Data Funnel**: Visual representation of data reduction
- **Statistics Dashboard**: Score distributions and sample applications
- **Transparent Reasoning**: See why the AI asks each question
- **Responsive Design**: Works on desktop and mobile

## Quick Start

```bash
# Install dependencies
npm install

# Start dev server
npm run dev
```

The frontend will be available at `http://localhost:3000`.

**Important**: Make sure the backend is running at `http://localhost:8000` before starting the frontend.

## Tech Stack

- **React 18** - UI framework
- **TypeScript** - Type safety
- **Vite** - Build tool and dev server
- **Framer Motion** - Animations
- **Recharts** - Data visualization

## Design System

**Typography**:
- Display: Crimson Pro (sophisticated serif)
- Body: DM Sans (clean sans-serif)
- Mono: JetBrains Mono (code and data)

**Colors**:
- Warm dark theme with amber and blue accents
- High contrast for readability
- Professional yet inviting

## Project Structure

```
src/
  api/          - API client functions
  components/   - React components
  hooks/        - Custom React hooks
  lib/          - Types and utilities
  styles/       - Global CSS
  App.tsx       - Main application
  main.tsx      - Entry point
```

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run preview` - Preview production build
